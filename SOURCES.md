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

## First geometry recovery (2026-11-15)

- `src/game.exe/vector_rotation.c` and `rotate_vector.c` adapt
  `../tenchu-decomp/src/main.exe/EFFECT.C:4105` and `:4220`, at the revision
  above. `geometry.h` uses its minimal `include/psxsdk/libgte.h` ABI declarations.
  T1 compiler relocations prove exact full-span identities at T2 `8005ee14`
  and `80060268`; rebuilding the complete T2 executable verifies the imports.
- `vector_length.c` consults the adjacent T1 `GetVectorLength` but changes the
  algorithm only as established by JP `8005eec0..8005ef90`: builtin absolute
  value, threshold 32767 and arithmetic right shift by eight.
- `vector_cosine.c` is reconstructed from JP `8005ef90..8005f094`, with typed
  SVECTOR operands. A private m2c draft incorrectly inferred the length routine's
  arguments as signed halfwords; direct instruction review and overflow/threshold
  cases establish full 32-bit arguments.
- `tools/t1_candidates.py` dynamically reuses the reference checkout's
  `tools/shared_symbols.py` (`infer_symbols`, image/symbol readers) and its
  `ElfObject`/`Relocation` definitions, with bytecode writes disabled. It checks
  the existing T1 output against retail and checks the linked ELF spans. The
  report remains a proposal until T2 caller/data review and exact compilation.
- `tools/check_geometry.py` adapts the original-instruction setup and bounded
  leading-zero GTE hook from the PC port's ignored
  `private/tenchu2-campaign-20261108/math-oracle.py`. Inputs are generated from
  arithmetic edges and a fixed seed; no captured state or original bytes are
  embedded. Its scope is these scalar routines, not a PS1 emulator framework.

## Allocator release and size recovery (2026-11-15)

`src/game.exe/memory.c` (initially `memory_release.c`) and `include/memory.h` use the T1
`src/main.exe/{VALLOC.C,vmemory.h}` naming/algorithm reference, then reconstruct
JP `800143e8..80014510` from original instructions. T2 reverses the two header
fields, changes release traversal/coalescing and return value, and combines the
allocated-size and maximum-free queries. No T1 memory layout or error handling is
copied into those routines. `LastAllocation` at `8008e464` is source-derived.

`tools/check_memory.py` reuses the bounded instruction runner already adapted
for geometry. The initial release/query increment used the unrecovered retail
allocator for setup; that setup was not counted as recovered C.

## Complete allocator recovery (2026-11-15)

`memory.c` now recovers the complete contiguous `800140bc..800146a8` allocator:
allocation, resize, release, size query and compaction. JP instruction review and
the existing PC `jp-game/c/{800140bc,800141d8,80014510}.c` analysis establish T2's
changed behavior. The readable source uses the default GCC 2.8.1 profile throughout.
Header-size subtraction occurs before requested-size subtraction; retaining those
as two assignments reproduces the original code without exceptional flags.
The external `memcpy` address `8007f960` is corroborated by its instructions and
the prior JP SDK identification.

The bounded memory fixture now exercises allocation rounding and split thresholds,
null/zero resize, seven grow/shrink/relocation cases, and seven compaction cases.
Payload checks include overlapping downward slides. These are isolated allocator
checks against both original and rebuilt code, not ordinary-play evidence.

## System and file recovery (2026-11-15)

`cleanup.c`, `system_error.c`, `file_{hash,load,pack,begin}.c` reconstruct the
reviewed JP spans recorded in `reference/game-functions.tsv`. Existing PC
`jp-game/c/` analysis supplies control-flow hints, checked against the original
instructions. Names other than the T1-derived `SystemOut` are descriptive,
not recovered debug symbols. `include/cd.h` uses the ABI layouts and constants
from T1 `include/psxsdk/libcd.h` and the `VSyncCallback` declaration in `libetc.h`.

`HashFileName` matches the ASCII path hashes used by the existing PC volume
reader. The game implementation retains the SDK `toupper` call and byte truncation:
high-byte behavior must not be replaced with ASCII-only or Unicode case mapping.
`check_files.py` compares 333 hashes, packed lookup/size/path restoration, cleanup
duplicate/RNG effects and eight read-setup branches. The read-setup cases stub
only disc lookup and polling; they do not validate actual CD transport.

GAME.EXE `8001524c` copies the pointer at `800128e0` (`800d0610`) into the fixed
read buffer. Its callers at `8006325c`, `80063418`, `80064a8c` pass the movie,
event and datamng module paths at `80013180`, `800131c4`, `8001328c`, respectively.
This establishes all three game module load addresses. Other module addresses
and overlay GP/data ownership remain under review.

The optional broader comparison in `tools/t1_candidates.py` adapts the
normalization rule from T1 `tools/xbuildnames.py`: preserve R/COP words and
relative branches, mask jump targets and other I-type immediates. It records
nonrelocation changes and competing source names. Tiny wrappers can match despite
unrelated behavior; in particular, T1 TIM-loading wrappers also match T2's
`80072f60` SDK wrapper. No name transfer is justified by that shape alone.

## File polling (2026-11-15)

`file_poll.c` reconstructs JP `80015394..80015508`, using the original state
dispatch and existing PC Ghidra export as control-flow evidence. SDK calls retain
their original polling modes, retry loops, seek/pause commands and buffer lifetime.
The 16-byte command-location buffer's extent is inferred from the frame and the
following mode word; it is passed to both position conversion and seek control.

This review corrects `DiscFile` at `800934d8` to a 16-byte volume record containing
an absolute sector, byte size and directory/name hashes. The separate SDK
`CdlFILE` for VOLUME.DAT begins at `800934c0`; its 24-byte extent ends at that
record. It also identifies `8008e4a4` as the remaining-sector counter, initialized
by BeginFileRead and updated by CdReadSync, rather than an immutable initial count.

Thirteen additional instruction fixtures cover idle/invalid states, drive readiness,
mode retry, seek completion/errors, read submission/errors, remaining sectors and
completion. CD transport responses are stubbed; position conversion and the
recovered allocator execute normally. Completion checks include real shrink and
downward compaction with preserved payload, plus fixed-buffer ownership retention.

`pointer_bundle.c` reconstructs adjacent JP `80015b24..80015bbc`. Calls in the
image-list loader at `8001779c` and asset/effect consumers at `8001c320`,
`8003a4a0`, `8004cee4`, `8004d434` and `800520b0` corroborate a count followed by
relative pointers. Relocation adds the table base plus four, sets the count's high
bit and skips already-marked tables. Release delegates to the allocator only for
a marked table; an interior pointer is consequently ignored by the allocator.
The names are descriptive. Fixtures cover wraparound, repeated relocation, empty
tables and both allocated/interior release paths.

## Volume lookup draft (2026-11-15)

`nonmatching/game.exe/file_disc.c` reconstructs JP `800155c0..80015b24` from
original instructions and the prior PC `jp-game/c/800155c0.c` export. The PC
`tenchu2/volume.rs` reader corroborates header counts, directory entries and file
records. Names for the directory index, LRU cache and current page are descriptive.
The header word at offset four is not interpreted. SDK `CdSearchFile` and position
conversion declarations follow T1's minimal libcd ABI, with JP call addresses
verified in the original lookup.

`tools/check_volume.py` reuses the existing bounded MIPS runner and compile/link
pipeline. Its generated volume spans ten record sectors, exercising cache eviction
and page boundaries. Optional real-disc checks read only metadata sectors and
derive resource names from the user's executable/configuration; no disc records,
names or bytes are embedded in fixtures. The C draft is linked at a spare RAM
address for original/draft comparisons, never into the matching image. Stack-layout
and instruction differences remain documented in PLAN.md; this is humanisation
progress, not verified matching C coverage or ordinary-play validation.

## Controller lifecycle and commands (2026-11-15)

`pad_{control,reset,input,history,vibration}.c` reconstruct the nine JP spans in
`reference/game-functions.tsv`. T1 `src/main.exe/PADCMD.C`, `padcmd.h`,
`game_types.h` and `include/psxsdk/libpad.h` provide naming, protocol constants,
SDK declarations and history/command context. Existing PC JP Ghidra exports and
the original instructions establish the different T2 data layout and behavior;
no T1 port record or command-table layout is imported.

The report copy and SDK buffer/actuator pointers establish the 38-byte port records
at `800934e8`. Input consumers establish the axes at input offset 8 and seven-word
history at offset 12. Unknown input/header fields stay unnamed beyond their offsets.
The vibration-disable byte is `8001000e`; saved analog mode is `800107df`.
`PadConsumeUpdateFlag` at `8007cf70` reads/clears `8008e340`, which SDK communication
at `8007db28` sets. This is a descriptive name, not a recovered SDK symbol.

`check_pad.py` uses finite direct-state instruction fixtures. SDK transport and
VSync are stubbed for port/lifecycle checks. Analog mapping, history/command and
vibration checks execute directly and assert their boundary behavior. They are not
a new raw-input replay workflow or evidence of ordinary play.

## Controller packet decoder and read-only data (2026-11-15)

`pad_read.c` reconstructs the complete JP `80015d38..800161c0` decoder and its
seven-entry dispatch table at `80012088`. The earlier PC `jp-game/c/80015d38.c`
export guides control-flow review; original instructions establish signed/unsigned
halfword and byte operations. T1's report/state protocol names are reused, while
the T2 sign/magnitude conversion, mapping table and actuator/update behavior remain
T2-specific. No SDK code or jump-table bytes are copied into source.

The normal compiler generates the dispatch table. `config/units.json` records
ownership of its 28-byte read-only span; the linker places it at the original
address and the complete-image comparison verifies it. Added fixtures cover
connection-state branches, all 256 axis byte values, timer boundaries, multi-bit
physical mappings and alignment-result/update-flag interactions. Both original and
rebuilt executions use the real SDK read-and-clear flag routine, with transport
responses stubbed at their SDK entry points.

## Executable launch and saved-state initialization (2026-11-15)

`executable.c` reconstructs JP `80014870..80014990`; T1 `FILEIO.C`'s
`LoadExecEx` provides context, but T2's cleanup traversal, retry sequence and
stack setup come from its own instructions. `include/executable.h` uses the
60-byte EXEC ABI in T1 `include/psxsdk/libapi.h`, plus the CD/callback declarations
from `libcd.h` and `libetc.h`. The launch name is descriptive. Its loading-screen
callee at `8001473c` remains original bytes in this increment.

`nonmatching/game.exe/save_state.c` reconstructs JP `80014990..80014acc` from
original instructions. The PC port's `crates/tenchu-core/src/tenchu2/progress.rs`
corroborates the eight-byte mission record and initial stock/record values;
`jp-menu-code/c/{8010bb40,8010ff30}.c` corroborate record access. Game consumers
`8002f6f4`, `80016784`, `80062310` and `80064494` identify the difficulty option,
effects volume, save-enabled flag and game-over idle timeout. Saved fields without
verified meanings retain offset-based names. The original stock stride is thirty
bytes even though the PC model currently exposes twenty-one item slots.

`tools/check_system.py` reuses the bounded MIPS runner. Seven original/rebuilt
launch scenarios stub the loading screen and SDK/callback environment. Four
original/draft save checks use real SDK memset and validate the entire state,
surrounding guards and clear-call sequence. The save draft's instruction mismatch
remains documented in PLAN.md and excluded from matching coverage. No ordinary-play
or cross-executable runtime verification is claimed.

## TIM, sprite and loading-screen recovery (2026-11-15)

`loading_screen.c`, `image_load.c`, `image_bundle.c` and `sprite.c` reconstruct
the six spans in `reference/game-functions.tsv`. T1 `src/main.exe/IMAGES.C` and
`include/psxsdk/{libgs,libgpu}.h` provide the GsIMAGE/GsSPRITE/ordering-table/RECT
ABIs and initialization context. T1 `FILEIO.C`'s loading splash is substantially
different; no T1 splash behavior is substituted into T2.

Original JP instructions and the existing PC `jp-game/c/` exports establish the
T2-specific palette mutation, bundle lifetime and loading sequence. The PC
`crates/tenchu-assets/src/tenchu2/texture.rs` and `docs/tenchu2-reuse.md` independently
record the palette rule and pixels-before-palette upload order. The prior JP
function inventory identifies SDK GsGetTimInfo, GsSortSprite and GsSwapDispBuff;
their ABI/use is corroborated by the callers and original instructions.

`tools/check_graphics.py` creates synthetic TIMs and uses the existing bounded
runner. It compares complete palette/source buffers, parsed descriptors, sprite
fields (including untouched padding), allocator lifetimes and GPU-call snapshots.
Only transport/presentation/file acquisition are stubbed. No game pixels or TIM
files are embedded, and no rendered or ordinary-play evidence is claimed.

## Function inventory and broader T1 comparison (2026-11-15)

`tools/inventory.py` reads the target's local spim metadata and optional prior
function TSVs. The PC ignored `jp-current-functions.tsv` supplies later boundary
work absent from its older `jp-game/functions.tsv`; metadata input hashes are
recorded in the generated report. Reviewed local spans override automatic windows,
while discarded internal entries, inconsistent extents and gaps remain visible.
Direct-call and data-pointer observations are derived from the user's verified
image. Reports remain ignored and are not an audited completion count.

`tools/t1_reference.py` factors the existing read-only T1 object/image/ELF checks
out of `t1_candidates.py`. `t1_similar.py` adapts mnemonic four-gram Jaccard ranking
from T1 `tools/findsimilar.py`, adding bounded sequence comparison, preserved GTE
command words, explicit alternative candidates and call-name differences. The
named-callee approach also consults T1 `tools/callmatch.py`; this tool makes weaker
proposals, without its unique-signature identity claim. T1 object call relocations
supply names when address aliases would otherwise hide SDK callees.

PC `docs/tenchu2-reuse.md` supplies an independent control for the newly ranked
GetMoveSpeed/GetDirection/PlayMotion relationships and records the behavioral
differences. Similarity never overrides that T2 evidence. No reference source,
names or build files are modified by these tools.


## Movement and motion playback recovery (2026-11-15)

`move_speed.c`, `direction.c` and `motion.c` use T1 `HUMAN.C`/`ACTION.C` for
names and algorithm context at the reference revision recorded above. The T1
similarity report independently locates movement, direction and stepping. T2's
instructions determine every parameter order, changed layout, branch and arithmetic
boundary; T1 behavior is not substituted. `include/model.h` uses the SDK
GsCOORDINATE2 ABI from T1's `include/psxsdk/libgs.h`; model prefix meanings are
limited to fields corroborated by T2 consumers.

PC `docs/tenchu2-reuse.md`, `crates/tenchu-core/src/tenchu2/motion.rs`, shared
`crates/tenchu-core/src/motion.rs` and `crates/tenchu-assets/src/tenchu2/motions.rs`
provide independent movement/pose/clip-format evidence. The existing ignored
`private/tenchu2-campaign-20261108/pose-oracle.py` supplies the bounded MVMVA hook,
clip loading and recorded-event format reused by `tools/check_motion.py`.
Its optional JP motion library and pose records are read in place, never copied
into Git or rewritten. The new synthetic cases cover original signed-short
negation at -32768, which the PC scalar model currently widens instead.

The fixture reads the user's Hermite table and runs the original GTE evaluator
with only its COP2 operations implemented; it checks MAC results, not saturated
IR outputs. Matrix publication is stubbed while its calls/rotation arguments are
checked. Complete synthetic state buffers and padding/guards are compared, plus
optional previously recorded pose states. No input replay framework is introduced,
and this is not ordinary-play evidence.


## Motion library, manager and selection recovery (2026-11-15)

`motion_setup.c` reconstructs JP `8001a534..8001acdc`. T1 ACTION.C supplies
LoadMotion/SetupMotionRegist/SetupMotionManager/UpdateMotion naming and algorithm
context, but its library format, setup signatures and selection semantics differ.
The JP instruction spans, PC `jp-game/c/` exports and `tenchu2/motion.rs` establish
T2 layouts, local/common lookup, repeat selection, normalization and the partial
overlay's final-bone bug. `OverlayMotion` is a descriptive recovered name.

The loader's only prefix-table cross-reference reads it; `const unsigned char`
reproduces the original scheduling under the normal compiler profile. Path strings
and the common registry at `800d2f68` remain address-bound original data. The latter
belongs to the already identified game data module and is not claimed as recovered
GAME.EXE data. Registry terminator ownership and dangling manager fields follow
original instruction reads/writes, including the null-entry id read on a miss.

`tools/check_motion_setup.py` extends the existing bounded motion and allocator
fixtures with synthetic clips and registries. It uses real sprintf/allocator and
stubs only file acquisition. Complete-buffer and heap checks cover setup/release,
missing/duplicate registrations, local/common lookup, zero/negative part counts,
16-bit blend edges, normalization and selective restoration. Existing private
pose replay exercises the newly compiled selection/overlay functions unchanged.


## Models, coordinates and vertex colors (2026-11-15)

`model_color_effect.c`, `model_coordinates.c`, `model_create.c` and `model_free.c`
recover the spans recorded in the reviewed function table. T1 `3DCTRL.C`'s
UpdateCoordinate/UpdateCoordinate2 and SDK libgs/libgte headers establish coordinate
context and ABI. T2's reviewed SDK names distinguish RotMatrixYXZ at `80070490`
from RotMatrixZYX at `80070720`; generic T1 wrapper similarity alone is insufficient.
The remaining names in this group are descriptive.

PC `crates/tenchu-assets/src/tenchu2/model.rs` validates the MDL header, 16-byte bone
records, packed vertices and parent/position fields. Original JP instructions and
`jp-game/c/{80017d34,80017e38,800181a4}.c` establish relocation, model-root layout,
allocation, lifetime and color-bank behavior. The constructor proves that the
motion Y scale is the root rotation's pad field; the model header now replaces the
previous opaque prefix with that verified structure.

`nonmatching/game.exe/model_color_table.c` retains the understood RGB conversion
and backup algorithm without fabricating retail's unexplained 32-byte stack frame.
`tools/check_models.py` links it at reserved fixture RAM and redirects its original
entry only in a third emulator instance. Synthetic model/color/coordinate fixtures
compare complete state and heap layouts. SDK initialization and both rotation
routines execute with a synthetic identity matrix representing their initialized
startup state. No MDL, color data, RAM capture or generated binary is committed.


## Model projection and draw dispatch (2026-11-15)

`model_project.c` and `model_draw.c` reconstruct JP `80018030..800181a4` and
`800183c0..800185fc`, including the switch table at `80012170`. T1 `3DCTRL.C`
GetModelDrawDepth/DrawModel/DrawClip give algorithm context only: T2's header,
mode flags, return values, scratchpad policy and renderer differ. Names are
descriptive, not recovered T2 symbols. PC `tenchu2/visibility.rs` independently
corroborates the actor origin depth scale and ±320/±240 bounds; original JP
instructions and callers establish the sprite and dispatcher details.

Signed vertex/face count loads refine `ModelHeader`; caller sign extension
refines the sprite wrapper's priority parameter while its SDK forwarding remains
unsigned. `model_draw.h` records the eight-byte projected vertex record and
reviewed draw-state addresses. The three vertex projectors and large face
renderer remain original handwritten instructions, not claimed as recovered C.

`tools/check_model_draw.py` reuses the existing bounded instruction fixture and
checks complete model/sprite buffers, output guards, call order and global state
with synthetic projection results. SDK matrices/projection and polygon routines
are stubbed explicitly; the work-base accessor and sprite wrapper run normally.
Artificial negative SDK depths expose wrapper signedness, without implying that
retail's SZ depth register produces negative values. No new raw-input framework,
asset data or generated disassembly is committed.


## Handwritten ordering and spline source (2026-11-15)

`ordering_compact.s` reconstructs JP `8001861c..80018688`. The exact DMA tag
layout, fixed 2,048-entry table and presentation callers at `800173c4`/`80017538`
establish its purpose. Its manual temporary-register plan and `addiu t9,zero,0`
are assembly provenance evidence; the descriptive name is not a T2 symbol.
The source is reviewed and annotated rather than importing a generated listing.

`spline_evaluate.s` reconstructs JP `8002f628..8002f6f4`, using T1
`src/main.exe/eval_spline_gte_.c` and `docs/gte-policy.md` for algorithm/provenance
context at the recorded reference revision. T2's 204-byte implementation differs
from T1's 220-byte helper: its second key is adjacent to the first, following
T2's verified `SplineControl` layout. Original JP instructions determine all
loads, GTE command bits, CPU shifts and MAC-result reads. T1 classification alone
is not treated as proof for unrelated T2 routines.

The manifest's `kind: "asm"` separates these reviewed assembly spans from C and
from still-preserved original bytes. `tools/check_ordering.py` compares synthetic
whole DMA lists without running the GPU. `tools/check_motion.py` continues to
use the PC oracle's bounded MVMVA implementation, now with direct signed-edge
cases and unchanged private pose replay. No SDK binary, generated disassembly
or game data is imported into versioned files.


## CPU model vertex projection (2026-11-15)

`model_project_software.s` reconstructs JP `800188b8..80018b34`. The verified
`DrawModelInstance` mode-five caller establishes its input ABI. Original
instructions and PC `jp-game/c/800188b8.c` establish matrix scaling, individual
64-bit product shifts, low-word perspective multiplication, halfword output,
count+1 behavior and clipping. T1's distinct renderer is not substituted.

The hand-planned register use, direct COP2 H read, explicit zero-immediate and
trapping subtraction distinguish this from a compiler-generated C residual.
Reviewed product/row macros express repeated arithmetic while retaining every
instruction. The source-kind manifest counts it only as handwritten assembly.
`tools/check_model_vertices.py` extends the existing bounded instruction-machine
workflow with synthetic input buffers and a single raw H-read boundary. It uses
no assets, captured RAM, copied generated listing or new input-replay framework.


## Batched GTE model projection (2026-11-15)

`model_project_batch.s` and `model_project_clamped.s` reconstruct JP
`80018688..800188b8` and `80018b34..80018e6c`. Original instruction review and
verified draw-dispatch callers establish the normal/clamped variants. Their
register layout, directly scheduled COP2 operations, unused scratch initialization
and shared body support handwritten provenance. `include/model_project_batch.inc`
names the common pipeline and per-vertex clipping operations; expansion preserves
all delay slots, RTPT command words and complete linked spans.

The existing PC `visibility-oracle.py` was inspected read-only for its projection
boundaries. Its actor RTPS/scenery fixture is not reused as proof of these distinct
RTPT batches. `tools/check_model_vertices.py` explicitly supplies RTPT outputs and
checks the surrounding load/read pipeline, rounded output triples and final
lookahead against synthetic data. Full RTPT arithmetic and scene rendering remain
outside this fixture; neither ordinary-play nor a complete renderer is claimed.


## Handwritten model face renderer (2026-11-15)

`model_faces.s` and its three semantic macro includes reconstruct the complete JP
`80018e6c..8001a534` span, including the inline seven-mode table. Original branches
and the recovered motion entry at `8001a534` establish the final extent; the prior
Ghidra 5,776-byte extent cuts off 56 bytes of the quad subdivision link tail.
The manual register contract, shared non-ABI handlers, inline table and directly
scheduled COP2 instructions support handwritten provenance. No generated listing
is committed or counted as C. T1's distinct `DrawTMD.c` remains only context.

PC `crates/tenchu-assets/src/tenchu2/model.rs` corroborates the 28-byte face record,
UV/page/palette and shade fields at the recorded PC revision. JP signed offset
loads establish the broader negative-fourth-offset triangle test. The PC scenery
renderer comments also corroborate the two-pass fog interpretation; retail
instructions determine the packet fields, opaque exceptions, subdivision,
ordering and retained writes. SDK instructions at `80073c68..80073c6c` establish
the ZSF3 initialization used by the fixture.

`tools/check_model_faces.py` extends the existing bounded instruction-machine
workflow with synthetic MDL faces/projected vertices and complete packet/ordering
comparisons. NCLIP and AVSZ3 are the only COP2 commands implemented there. It does
not import captured RAM, disc assets, generated code or another input framework,
and does not establish full GTE arithmetic, rendered output or ordinary play.


## Actor creation and bone dimensions (2026-11-15)

`actor_create.c` and `model_dimensions.c` reconstruct JP `8001b5ac..8001bcd4`
and `8002f11c..8002f2ac`. T1 `src/main.exe/HUMAN.C::CreateHumanoid` supplies
algorithm/type context only; T2's table-driven creation, inline models/motion,
weapon loading and kind-specific rules are independently recovered. The standard
`setVector` macro is adapted from T1 `include/psxsdk/libgte.h`, preserving its
comma-expression form. All sources match with the normal T2 compiler flags.

PC `crates/tenchu-assets/src/tenchu2/{registry,weapons}.rs` corroborate the
character/weapon/cast layouts. `crates/tenchu-core/src/tenchu2/actor.rs` supplies
the dimension algorithm context; existing private `physics-oracle.py` and
`runtime-oracle.py` establish previous/home/destination and velocity field usage.
The private JP C exports seed instruction review, without being copied into source.
JP voice entry `8001ec68` and PC `tenchu2/world.rs` establish actor offset 0x19
as the voice bank, not a texture slot. Unknown fields retain their offsets.

`tools/check_actor_setup.py` reuses the bounded instruction-machine and existing
synthetic model/allocator fixtures. It exercises real model, motion and collision
callees with owned synthetic resources, stubbing only weapon file transport and
the terminal equip operation. No asset definitions, model data, RAM captures or
generated decompiler output are committed, and no ordinary-play claim is made.


## Actor inventory, texture classification and collision setup (2026-11-15)

`actor_inventory.c`, `actor_texture_kind.c`, `actor_collision.c` and
`actor_weapon.c` reconstruct JP `8001bcd4..8001bed4`, `8001eb44..8001ec68`
and `8001f728..8001f768`. Original instructions determine their types, arithmetic,
RNG sequence and globals. The classifier's two callers in `8001bed4` establish
texture-slot relocation; actor voice-bank assignment is separate. The original
compiler's access form requires a signed-short loot amount and PsyQ vector macro
address expressions, with no exceptional build flags.

PC `crates/tenchu-assets/src/tenchu2/loot.rs` corroborates the six destination
indices and eight-byte module rows. Existing private `loot-oracle.py` and
`jp-loot-oracle.jsonl` supply 13,000 prior JP state/RNG records, replayed read-only
by `check_actor_helpers.py` using the imported, hash-checked data module. Synthetic
cases separately check the 21st cleared byte, repeated destinations, high-bit
fixed counts and unrelated actor bytes. No rows or recorded states enter Git.

T1 `HUMAN.C::CreateHumanoid` and the PC private `weapon-oracle.py` provide body
collision context. `nonmatching/game.exe/model_part_collision.c` reconstructs
JP `8002e8f8..8002e9e8` but remains four bytes shorter due to a register-copy
difference. It is linked only into a third instruction fixture for lifecycle and
body checks, never treated as matching C or reclassified as handwritten assembly.
The terminal equip operation and fatal error are explicit fixture boundaries;
collision stores, memset and original SDK RNG execute normally.


## Actor model/texture resource loader (2026-11-15)

`nonmatching/game.exe/actor_resources.c` recovers JP `8001bed4..8001c4c8`.
Original instructions and the two classifier callers establish the six-slot
texture placement table, signed-short classifier return and two-pass ownership.
T1's model/image helpers provide context but have a different resource layout;
no T1 loader is copied. The PC private JP export is an analysis seed only.
The draft retains the freed temporary model read, filename-wide cache updates,
map-12 replacement and pack-pointer/size lifetime quirks. Register/stack/induction
differences remain explicitly nonmatching despite the equal emitted byte count.

`check_actor_resources.py` extends the existing bounded instruction fixtures with
owned synthetic MDL, TIM, ARC and CAB data. It executes the real model, allocator,
pack, palette and SDK code; only file transport/existence and GPU uploads are
supplied. Original, exact rebuild and separately linked C draft agree in 120
cases, including retained CLUT descriptors and an empty-cast dangling pack. It
commits no assets or captures and does not claim rendered output or ordinary play.


## Actor queries and aim selection (2026-11-15)

`actor_find.c` and `actor_aim.c` recover JP `8001c4c8..8001c8f0` exactly.
T1 `HUMAN.C::{GetHumanoid,GetNearestHumanoid}` supplies naming/algorithm context,
not directly imported code. PC `tenchu2/control.rs::find_target` and
`tenchu2/items/aim.rs::target` corroborate eligibility, cone and squared-length
semantics. Original instructions determine the combined signed query, type
widths, vector arithmetic, part-one origin and tie order.

`check_actor_queries.py` reuses the bounded instruction-machine workflow and the
LZCS/SQR/GPF subset of PC private `camera-oracle.py`, also used by its existing
`aim-target-oracle.py`. Its optional replay reads all 1,000 saved
`jp-aim-target-oracle.jsonl` records in place. SDK normalization/square-root code
executes; only the world-point helper is supplied, as in the original oracle.
Synthetic cases add signed counts, direct-kind queries, state/health distinctions,
wrapping edges and exact dot-threshold neighbors. No snapshots/assets enter Git,
and no transformed model or ordinary-play result is claimed.


## Actor action changes, overlays and context (2026-11-15)

`actor_actions.c` reconstructs JP `8001f304..8001f628` exactly. T1 ACTION.C remains
context for the already-recovered selectors; the actor-level wrappers are reviewed
from T2 instructions. PC `tenchu2/actor.rs::{change_motion,overlay_motion,
update_velocity}` corroborates behavior. Its additional port features are not
imported. Original stores establish the current actor/motion/rotation/velocity
globals, overlay marker and the reviewed mission-statistics prefix at offset 0x0a.
The remaining statistics fields are explicitly unknown.

`check_actor_actions.py` reads the existing private `jp-actor-oracle.jsonl`
(12,132 records), `jp-characters.json` and `jp-motion-library.json` in place.
Registry relocation and synthetic clip headers follow `actor-oracle.py`, using
the verified original JP data module and retaining that oracle's tangent/contact
boundaries. Real selection/overlay and SDK velocity arithmetic execute, and full
actor/model/control buffers agree between original and rebuilt instructions.
Additional owned fixtures isolate failed fallback, signed/counter edges, context
retention and X/Z-only root commits. No exported data or captured state enters
Git; these checks do not establish contact handling, transforms or ordinary play.


## Actor weapon equipment, attack contacts and model swaps (2026-11-15)

`actor_equipment.c` reconstructs JP `8001f768..8001fcbc` exactly. T1
`src/main.exe/APPEAR.C::{SetupWeapon,EquipWeapon}` provides context at the recorded
T1 revision, not copied code or T2 symbol evidence. Original JP instructions
establish mode meanings, kind groups, collision-field stores, signed-short
indices and voice-call ordering. The attack record's reviewed prefix remains
opaque except for its mask at offset 12. The actor's attack index and four trail
pointers are corroborated by the existing PC private weapon oracle and assets
`crates/tenchu-assets/src/tenchu2/weapons.rs` at the recorded PC revision.

Original `8003c888` establishes that a null point clears trail offset 0xc2 and
returns without freeing memory. Its nonnull ring-buffer path is not recovered
in this increment. The contact loop's SLLV establishes mask repetition for bones
32..63; the matching source retains that target-compiler behavior rather than
claiming portable C shift semantics for out-of-range indices.

`check_actor_equipment.py` reuses private `weapon-oracle.py` and reads its existing
`jp-weapon-oracle.jsonl`, `jp-characters.json` and `jp-attacks.bin` in place. Weapon
rows come from the hash-verified disc executable. It retains voice/identity-world-
transform boundaries, while executing the real null-point trail updater instead
of replacing it. The old oracle's `freed` field is a call counter, not evidence
of deallocation. Additional owned fixtures check complete buffers/guards, field
retention, signed arguments, mask wrap, repeated weapon parts and zero radii.
No tables, captures or generated output enter Git, and no ordinary-play result
is claimed.


## Weapon/projectile ribbon lifecycle and drawing (2026-11-15)

`weapon_trail.c` recovers JP `8003c848..8003cb84` exactly. Original instruction
review establishes the 12-byte samples, 204-byte payload, signed halfword counters,
registration order, draw-time mutation and deferred removal. The effect allocator
at `8003b2bc` clears 248 bytes; its list helpers establish the link at offset eight.
Only the reviewed header and opaque payload storage are declared for generic
effects; their allocator/list implementation remains original coverage.

PC `crates/tenchu-core/src/tenchu2/effects/ribbon.rs` corroborates sampling, decay,
geometry and color behavior, and the shared use by weapons/projectiles/transformations.
Its owned Rust architecture is not copied. T1's effect sources provide context
but no direct ribbon implementation was identified. `POLY_GT4` and `setRGB0..3`
are adapted from T1 `include/psxsdk/libgpu.h` at the recorded T1 revision; original
T2 quad offsets and `80043a68` corroborate that ABI and the semitransparency flag.

`check_weapon_trails.py` reads the existing private `jp-ribbon-oracle.jsonl` in
place, following `ribbon-oracle.py`'s allocation/list/submission boundaries. It
executes original/rebuilt trail and clamp instructions, compares all saved states,
lifetimes and drawing records, and additionally checks full effect/quad buffers,
texture-field retention, guards and signed counter edges. The loop uses recovered
signed-short ring indices and explicitly narrowed color results under the normal
compiler profile. No captured states, generated exports or assets are committed.
These checks do not establish projection, pool pressure, GPU output or ordinary play.


## Actor update orchestration and head tracking (2026-11-15)

`actor_update.c` recovers JP `8001cbb8..8001d1d8` exactly. T1
`src/main.exe/HUMAN.C::ControlHumanoid`, at the recorded T1 revision, supplies
head-tracking algorithm context. T2's instructions establish its different
physics/control/pose order, map exceptions, draw registration and foot processing.
Names remain descriptive reconstructions, not T2 debug symbols. The short result
temporary is reused for pose eligibility and then relative head direction, with
no padding, dummy operations or exceptional compiler flags.

PC `crates/tenchu-core/src/tenchu2/world/update.rs` corroborates the actor tail and
effort counter. `terrain/probe.rs`, together with JP `8002ded0`'s material-0x200
branch, establishes that `8008e808` requests water avoidance. Only the material
halfword at actor offset 0x114 is newly named in the terrain record; other fields
retain unknown storage. The previously named motion_changes field at statistics
offset ten also receives distance increments and is now named effort.

`check_actor_update.py` reuses the private `actor-tail-oracle.py` boundaries and
reads its 10,000 `jp-actor-tail-oracle.jsonl` records in place. Owned edge fixtures
add suspended-context retention, option lifetime/order, negative health, visibility
exceptions, distinct foot results, strict travel threshold and overflow, angle
clamps/narrowing, zero-pitch retention and target retirement. Full actor/model/
statistics/list buffers and call order agree between original/rebuilt instructions.
Physics, input/AI, state control, pose/projection, coordinate and terrain bodies
are supplied boundaries; square root and direction run normally except explicit
direction-result edges. No captures or generated analysis enter Git. This is
bounded instruction evidence, not ordinary-play or complete actor simulation.


## Actor state dispatch, breath and camera input (2026-11-15)

`actor_dispatch.c` reconstructs JP `8001ee58..8001f304` exactly under the normal
compiler profile. The retail branch tree, signed-short drain interval, stores
and indirect state call establish the source and ABI. PC
`crates/tenchu-core/src/tenchu2/control/dispatch.rs`, at the recorded PC revision,
corroborates the priority, breathing and camera/item behavior. Its Rust driver
architecture and optional invulnerability path are not imported. T1's actor
control work remains context; this routine is recovered from T2 evidence.

JP's drowning call sign-extends a narrowed 16-bit vibration strength before
calling `80016634`; its large-motor parameter declaration is corrected to short.
The matching callee still stores only its low byte. `8008eada` is now named
CurrentAction because both state dispatch and overlays set this request. Script
and camera modes are loaded as complete words here; the old private setup wrote
only the script halfword, so owned fixtures also check nonzero upper halves.

`check_actor_dispatch.py` reads existing `jp-dispatch-oracle.jsonl` and clip
durations from `jp-motion-library.json` in place, following `dispatch-oracle.py`.
The real falling/water helpers execute during private replay; state, damage,
motion, ledge, recovery, dimensions, item and sound/vibration are supplied
boundaries. Owned cases isolate helper priority and return narrowing, breath and
health wrap, rumble argument width, synchronous death-action ordering, camera
filtering and item-button precedence. Complete actor/model/context buffers and
boundary arguments agree. No captured records or generated exports are committed;
this does not prove state-handler bodies, audio output or ordinary play.


## Falling and water actor controllers (2026-11-15)

`actor_falling.c` and `actor_water.c` recover JP `80021de8..80021f5c` and
`80022998..80022de4` exactly. The same PC `control/dispatch.rs` supplies reviewed
algorithm context, while original instruction/control-flow and caller checks
establish the C types, ordering, branch exclusions and signed arithmetic. The
named water depths follow that existing PC analysis. No Rust driver architecture
or alternative physics is imported. The newly named terrain height word is
at actor offset 0x110; surrounding unreviewed fields remain opaque.

`check_actor_dispatch.py` now exercises these C bodies both directly and through
the dispatcher, continuing to read all 24,000 private JP dispatch records in
place. Additional owned cases check signed height thresholds, captured wall state
across a synchronous action change, zero-health versus negative health, unchanged-
action surface/bottom movement, request retention, displacement/height/clip-frame
wrap, excluded kinds and effect ordering. State, damage, motion, ledge/recovery,
dimensions, item and audio/effect calls retain the earlier supplied boundaries.
Passing these checks does not establish those bodies, actual physics integration
or ordinary play. No disc data, captures or generated analysis are committed.


## Actor terrain physics and ordered contacts (2026-11-15)

`nonmatching/game.exe/actor_physics.c` reconstructs JP `8001d1d8..8001e318` from
the original instructions and callers. T1 `src/main.exe/HUMAN.C::DefaultActionHumanoid`
at the recorded T1 revision supplies terrain, wall and contact algorithm context.
PC `crates/tenchu-core/src/tenchu2/physics.rs`, `physics/contacts.rs`,
`terrain/probe.rs` and `terrain.rs` at the recorded PC revision corroborate T2
behavior and structure meanings. No Rust driver, optional gameplay changes or
T1 arithmetic thresholds are imported. All names are descriptive reconstructions.
The prior private JP `jp-game/c/8001d1d8.c` is an analysis seed, not committed C.

Original loads/stores establish the 16-byte terrain probe, signed blocked index,
combined lower/higher step-mask word and collision hit byte at actor offset six.
The signed wall-angle table uses -1 as its sentinel. Physics reads only the Y
halfword of a 16-byte terrain node, so its other fields stay opaque. Death and XA
declarations describe reviewed caller arguments; those bodies remain unrecovered.
The 104-byte retail frame is not reproduced by inserting unused storage.

`check_actor_physics.py` reuses private `physics-oracle.py` and `body-oracle.py`
boundaries, reads `jp-physics-oracle.jsonl` and `jp-body-oracle.jsonl` in place,
and loads terrain resources from the user's VOLUME.DAT with the existing volume
reader. The synthetic flat MCD follows the prior body oracle. The original
terrain queries, collision iterator, RNG, direction and velocity execute; world
transforms, death/audio and knockback motion selection are supplied. Owned cases
extend signed arithmetic, water narrowing, fatal-fall gates, audio branches,
ordered contacts and JP's knockback-angle/prop-push interaction. Full compared
buffers and boundary sequences agree, but the draft remains nonmatching and
these checks do not establish transforms, audio, contact detection or ordinary
play. No assets, saved records or generated output enter Git.


## Collision contact iterator (2026-11-15)

JP `8002edc4..8002ef04` and its physics/equipment callers establish the cursor,
64-bit contact mask, contact-count gate, explicit-index behavior and signed
halfword differences in `nonmatching/game.exe/collision_iterator.c`. The PC
`crates/tenchu-core/src/tenchu2/collision.rs` at the recorded revision corroborates
retained slots beyond the active prefix. Its expandable storage and multi-target
extensions are not copied. The iterator's original initial-loop register choices
remain unresolved despite equal text length; the draft is not matching coverage.

`check_collision_iterator.py` follows private `contacts-oracle.py` and reads
`jp-contacts-oracle.jsonl` in place. It executes the actual allocator, contact
generator/compactor and cover query, preserving inactive-tail state instead of
reconstructing it from expected query results. Only the prior bounded SDK world-
matrix, local-screen and 44-bit transform hooks are supplied. The iterator runs
at a separate address for C comparison. Owned cases check mask order, explicit
indices outside the active prefix, negative requests, zero/nonzero count gates,
signed position differences and unchanged distance/pad on failed queries. These
checks do not establish original contact generation as C, full GTE transforms or
ordinary play. No saved records, binary resources or generated output are committed.


## Contact generation and compaction (2026-11-15)

`src/game.exe/collision_compute.c` recovers JP `8002e9e8..8002edc4` exactly.
T1 `src/main.exe/CONFLICT.C::ComputeAllConflict` at the recorded reference revision
provides the transform-and-pair-testing algorithm context. T2's original code
establishes its compact 48-byte slot layout, two scratchpad phases, removal and
disabled-slot rules, owner exclusion, Y/X/Z overlap order and contact bit masks.
PC `crates/tenchu-core/src/tenchu2/collision.rs` corroborates these behaviors;
its expandable arrays, multi-target behavior and Rust ownership are not copied.
The private `jp-game/c/8002e9e8.c` remains an analysis seed outside Git.

SDK declarations for GsGetLw and RotTrans follow T1's pinned
`include/psxsdk/libgs.h` and `libgte.h`, corroborated by T2 call arguments and the
prior SDK-address export. GsSetLsMatrix's existing declaration moves to the common
model header because collision generation also uses it. Only reviewed collision
flag bits are named. Original 48-byte structure copies, full VECTOR copies and
signed loop counters are retained under the existing compiler profile.

The existing collision fixture now exercises the rebuilt contact generator in
all saved sequences, retaining its matrix/transform boundaries and original
allocation/cover calls. Additional owned cases check inactive-tail preservation,
compaction indices, disabled records, shared-owner exclusion, signed overlaps,
INT_MIN, 64-bit masks and full SDK/scratchpad/model/slot buffers. Its dense case
uses a bounded 300,000-instruction allowance; all other helpers still default to
100,000. This is isolated instruction evidence, not ordinary-play validation.


## Terrain probing and scratchpad stack (2026-11-15)

`nonmatching/game.exe/terrain_probe.c` reconstructs JP `8002ded0..8002e1d4`.
T1 `src/main.exe/CONFLICT.C::GetAreaMapVector` at the recorded revision provides
the centre/four-neighbour algorithm context. PC
`crates/tenchu-core/src/tenchu2/terrain/probe.rs` corroborates T2's category table,
step thresholds and masks. T2 instructions establish the signed width, cache
reset, shared fallback buffer, material bits, query order and scratchpad stack.
The private `jp-game/c/8002ded0.c` is an analysis seed only. The two step masks
now share a named union with the combined word used by physics and cache reset.
Other terrain-node fields remain opaque until their consumers are reviewed.

`include/scratchpad.h` adapts the SetSpadStack/ResetSpadStack inline-assembly
form from read-only `../mgs_reversing/src/common.h`, revision
`483f8b274deabb46bdd95e24d86f37eeb88bb0d9`. This is a separate implementation
reference, not a macro found in T1's SDK headers. T2's original instructions
reserve 24 bytes below `0x1f8000fc`, whereas that reference reserves four below
`0x1f8003fc`. The six hardware instructions are 24 bytes of reviewed inline
assembly, not compiler-generated C; the address load is emitted by the compiler.
They perform a real stack relocation, with the original stack restored before
the C epilogue. No game code from the MGS repository is imported.

`check_terrain_probe.py` reuses the existing terrain oracle's MCD relocation and
cursor meanings through the physics fixture and volume reader. It reads
`jp-terrain-oracle.jsonl` in place. Each map's initial probe cursor is seeded from
the immediately preceding saved ray; subsequent probes carry actual state,
comparing the complete result, cursors and material/index against saved records.
The earlier floor/ray records are not newly revalidated. Owned cases supply
height-query results to isolate category/step/water/cache decisions and signed
arithmetic; synthetic flat maps execute real height queries. Query arguments,
scratchpad stack use, restored registers, complete result/default buffers and
adjacent context agree. These are isolated instruction checks, not ordinary play.
The 760-byte draft still differs from the 772-byte original in register choices,
instruction scheduling and reuse of an option value that retail reloads. It
remains outside matching coverage; no forced loads or special compiler flags
are introduced. No game data, captures or generated analysis enter Git.


## Terrain height query and map layout (2026-11-15)

`nonmatching/game.exe/terrain_height.c` reconstructs JP `8002d960..8002ded0`.
T1 `CONFLICT.C::GetAreaMapLevel` and `ComputeAreaLevel` provide algorithm context,
but T2 changes the cell index, quarter-height starts, cache eligibility, mask
sampling, slope modes and return filtering. PC
`crates/tenchu-core/src/tenchu2/terrain.rs` and
`crates/tenchu-assets/src/tenchu2/collision.rs` at the recorded revision corroborate
those meanings. The prior private `jp-game/c/8002d960.c` is an analysis seed;
all operations and early-return state were checked against retail instructions.
No Rust architecture, optional map editing or additional input validation is
imported into the original query.

The query establishes all eight halfwords of TerrainNode, the 16-byte cell
descriptor and the map header's signed grid fields. The PC MCD parser supplies
the unused row-dimension meaning. Node coordinates, divisions, cell counts and
three quarter-bucket starts are signed where retail uses signed loads. The
material field is signed in the node but copied into the unsigned material
global. TerrainNodeIndex is a full word, including its zero value on cache reuse.
The header's first word remains unnamed because this query does not use it.

`check_terrain_height.py` reuses `terrain-oracle.py` and
`terrain-search-oracle.py` plus the existing fixture/volume reader. It reads both
JP JSONL datasets and MCDs in place, carrying actual state through floor, ray,
traversal and probe sequences rather than seeding each result. A fixture-only
entry redirect retains original callers while executing the separately linked
C height body. VectorNormal's signed IR transfers, SQR and GPF follow the bounded
private oracle; the existing square-root leading-zero hook is reused. Unknown
GTE operations fail. Ray/traversal calls have a bounded 500,000-instruction limit.
Those callers and SDK bodies remain unrecovered original instructions.

Owned cases cover signed division and halfword narrowing, exclusive upper bounds,
large wrapped spans and mask shifts, unsupported slope bits, ordered flat holes,
quarter starts, negative/zero counts, relative/base modes and cache transitions.
They compare complete context, read-only map buffers and saved registers; private
replay additionally compares each saved result and cursor. The draft remains
nonmatching (1,412 versus 1,392 bytes, both with 16-byte frames); no compiler-only
loads, padding or flags are added. All captured data and generated output remain
outside Git. This is instruction-level behavior evidence, not ordinary play.


## Terrain ray stepping and traversal (2026-11-15)

`src/game.exe/terrain_ray.c::TraceTerrainRay` recovers JP `8002e654..8002e8f8`
exactly under the existing compiler profile. The companion
`nonmatching/game.exe/terrain_traversal.c` reconstructs `8002e1d4..8002e654`.
T1 `CONFLICT.C::GetAreaMapPassage` supplies stepping/backtracking context; PC
`crates/tenchu-core/src/tenchu2/terrain.rs::{passage,traverse,ray_step,ray_query}`
corroborates T2's distinct count, normalization and water rules. Original JP
instructions and callers establish both signatures and shared result buffers.
The private `jp-game/c/8002e654.c` and `8002e1d4.c` are analysis seeds only.
The function and global names are descriptive reconstructions, not T2 symbols.

VectorNormalSS's signature follows T1's pinned `include/psxsdk/libgte.h` and
the reviewed T2 entry at `8006fe20`. Count <=0 uses it and SquareRoot0 before
shifting the normalized components; count zero also derives length/256 through
an unsigned result shift. Positive counts copy the complete SVECTOR. The two
function bodies retain their independently scheduled original normalization
and exit paths. Ray stepping uses the previous count in its termination test;
traversal uses the decremented signed halfword. Traversal's zero-mask branch
may skip beyond the requested remaining count, narrow the count on the next
test, and clear the node cache at an absolute height difference >=500. Its
blocked return backs up only when the current node is nonnull. These are
retail behaviors, not interchangeable generic raycasts.

`check_terrain_rays.py` reuses the height fixture, existing private terrain
records and MCD reader. It executes matching ray C and a separately linked
traversal draft with original height queries. Complete input/result/context
buffers, map state, SDK arguments and height-query order agree. Scripted height
responses isolate water transitions and the zero-mask skip branch: ordinary
successful surface queries require a set occupancy bit and do not expose that
branch. The two private datasets run without those scripted height responses.
The shared replay now compares both ray/traversal VECTOR buffers, including pads.

Owned extreme vectors demonstrate signed-overflow exceptions at the normalizer's
real MIPS `add` instructions `8006fe70` and `8006fe74`. The fixture checks the
exact instruction reached and that no result or terrain query precedes the
exception, following the existing projection-depth exception check. It does
not replace the exception with wrapping arithmetic. GTE transfers/SQR/GPF remain
the prior bounded model; the SDK normalizer itself remains original code.

The traversal draft's only remaining instruction difference, apart from shifted
epilogue targets, is a result-address `lui`: the compiler moves it into the
initial-query branch delay slot instead of retail's second copy at `8002e62c`.
It is 1,148 versus 1,152 bytes with the same 48-byte frame and is not matching
coverage. No forced instruction, barrier or special flag is introduced. No
private data or generated analysis enters Git; these fixtures are not play evidence.


## Nearby-object query and allocation replay (2026-11-15)

`src/game.exe/collision_nearby.c` recovers JP `8002ef04..8002f05c` exactly under
the normal compiler profile. Original instructions establish the retained VECTOR
pointer, signed excluded/cache fields, tick mask, table order, flag gates and
wrapped absolute-distance bounds. The descriptive name was already corroborated
by actor-control callers. PC `crates/tenchu-core/src/tenchu2/collision.rs::Cover`
at the recorded revision supplies algorithm context; its owned state, optional
indices and expandable collision storage are not copied. The private JP C export
is an analysis seed only. Low flag bits in 0x8240 remain unnamed.

T1 `src/main.exe/CONFLICT.C::{InsertConflict,DeleteConflict}` was reviewed for
the allocation compiler difference. T2 combines registration/removal, clears a
48-byte slot, checks capacity before an existing registration and defers removal
compaction; no T1 allocator is imported. The one-copy difference remains open.

`check_collision_iterator.py` now runs the separately linked allocation draft
alongside the iterator draft throughout the existing private JP contact records.
Generation and nearby-query bodies run matching C. Additional original/rebuilt
nearby cases cover full context and input preservation, pointer initialization,
signed cached results, stale indices, live origin movement, count edges, strict
axis bounds, overflow, exclusion and all flag bits. Private comparisons include
complete retained slot/model buffers and shared query state after add/remove/
nearby operations. No assets or records enter Git and no ordinary-play claim
follows from these instruction fixtures.


## Model world- and screen-point helpers (2026-11-15)

`src/game.exe/model_points.c` recovers JP `8002f05c..8002f11c` exactly. T1
`src/main.exe/3DCTRL.C::GetAbsolutePosition` at the recorded revision provides
the world-coordinate algorithm context; T2 accepts an optional vector pointer
instead of three scalar coordinates. T1's DrawClip/projection helpers and SDK
headers corroborate GsGetLs and RotTransPers. Existing local T2 declarations and
SDK addresses are retained. The private JP exports seed instruction review only.

Original instructions establish the distinct shared VECTOR/SVECTOR buffers,
default ProjectionOrigin, complete MATRIX lifetime, transform argument order
and signed screen-depth shift/narrowing. Names are descriptive and do not claim
T2 debug-symbol provenance. The existing model-drawing fixture now checks these
wrappers and full output/input/pad/guard state with supplied SDK matrix, transform
and projection calls. It also checks result/input aliasing and preserved registers.
This validates the wrapper ABI and arithmetic, not SDK projection accuracy or play.


## Actor recovery, defeat accounting and scene replay (2026-11-15)

`src/game.exe/actor_defeat.c` reconstructs JP `8002d4f8..8002d63c` exactly.
Original instructions establish the victim/killer pointer ABI, category and
player gates, signed map comparison, byte statistics fields, repeated-call wrap
and stealth-only ScriptMode reset. PC
`crates/tenchu-core/src/tenchu2/world/controls/injury.rs::credit` and
`tenchu2/world.rs::Statistics` at the recorded revision corroborate the counters
and late Tatsumaru rule. Its ownership/API and boolean shortcuts are not copied.
The previous `KillActor` name/short second parameter are corrected to the
descriptive `RecordActorDefeat(Actor *, Actor *)`. Physics's private oracle still
calls this event "death"; its saved schema remains unchanged. This function
does not set health, remove the actor or prevent repeated credit.

The initial `nonmatching/game.exe/actor_recover.c` draft recovered JP
`8001f628..8001f728`; PC
`crates/tenchu-core/src/tenchu2/actor.rs::normal_motion` corroborates recovery
selection and root commitment. Original signed-height loads, health zero test,
state switch, stores and ABI determined the C draft. Final scheduling initially
differed despite equal length/frame; the matching resolution is recorded below.

`check_actor_recovery.py` reuses existing owned action-machine boundaries and
adds read-only replay of private `jp-scene-oracle.jsonl` from `scene-oracle.py`.
The latter's bounded COP2 register-transfer/MVMVA model is adapted directly,
including 44-bit accumulation, signed translation, shift and IR saturation.
Unsupported command modes fail explicitly. Original GsGetLw caching and SDK
matrix/RotTrans instructions execute; this is a narrower boundary than supplying
world positions, but not a full GTE implementation. The matching world-point and
root helpers and separately linked recovery draft are compared across all saved
scene records with actual cache/epoch state retained. Owned cases separately
cover high-bit states, signed height, negative health, complete actor/context
buffers and defeat-attribution/counter edges. No captures, generated exports
or binary data are committed, and no ordinary-play claim is made.


## Recovery matching and ledge control (2026-11-15)

T1 `src/main.exe/humanoid.h::SET_MOTION` and
`src/main.exe/MOTION.C::{HangCheck,ActHANG}` at the recorded T1 revision were
reviewed read-only. T1 explicitly labels the action/speed macro as reconstruction
shorthand. Preserving those paired requests within each T2 recovery branch
produces the exact original 256 bytes under unchanged compiler flags. This
supports the statement grouping, not a claim that T2 used that particular macro
or original identifier. The matching source is now `src/game.exe/actor_recover.c`.

`src/game.exe/actor_ledge.c` reconstructs JP `80026100..800265e4` and the
17-word compiler jump table at `80012564` exactly. Reusing one scalar for the
check interval and release position reproduces retail register allocation.
A separate base-Y value and default 300-unit offset, conditionally
replaced by 600, reproduce retail load/branch scheduling naturally. T2's lateral
terrain probes, cached 5/30-tick check, input priority, nonplayer catch behavior,
climb speeds/frames and voice timing differ from T1 and come from JP instructions.

`nonmatching/game.exe/actor_ledge_entry.c` reconstructs JP `80021f5c..800227d8`.
The private JP exports (`jp-game/c/80021f5c.c`,
`jp-controllers/c/80026100.c`) are analysis seeds. PC
`crates/tenchu-core/src/tenchu2/control/ledge.rs` at the recorded revision
corroborates the algorithm and map-23 unlock, without importing its architecture.
JP instructions determine structure offsets, signed loads/return, table indexing,
node-cache handling, fan/search order and wrapping arithmetic. The draft's
2,164-byte text/96-byte frame differ from retail's 2,172/120; it is not matching
coverage and receives no padding or exceptional compiler flags.

`PlayActorSound`'s VECTOR * first parameter is corrected from its JP body at
`8001ecb4` and call sites. StoryState, LedgeCheckResult and TerrainLedgeTransitions
are descriptive reconstructed names. RumbleActor's pointer/two-short call ABI
is observed here; audio/rumble bodies remain original code in the image.

`check_actor_ledge.py` adapts the existing private `ledge-oracle.py` replay
layout and reads `jp-ledge-oracle.jsonl`, motion metadata and disc MCDs in place.
It reuses the owned motion-library loader and MCD relocation code. Private
replay executes actual height, movement, action selection and recovery routines,
with the old oracle's root, voice, positional sound, rumble and tangent stubs.
A fixture-only entry redirect makes matching controller calls execute the C
entry draft. Full retained buffers, saved registers, terrain query/context and
call order are compared in addition to the saved expected schema.

Owned supplied-height and supplied-entry cases isolate category/material gates,
signed dimensions, threshold/overflow arithmetic, two-of-three and retry rules,
local release-Y lifetime, short-return narrowing, action precedence, timer wrap,
camera identity, sound timing and hidden-mission coordinate boundaries. Supplied
responses are explicit ABI boundaries, not physical map-play claims. The scene
fixture now uses matching recovery directly. No private data is committed and
none of these instruction checks establishes ordinary-play completeness.


## Actor feedback and sound playback (2026-11-15)

`src/game.exe/actor_audio.c`, `actor_rumble.c` and `audio_play.c` recover JP
`8001ec68..8001ee58`, `8001fcbc..8001fd24` and `80016a14..80016b9c` exactly.
T1 `src/main.exe/SEMNG.C::{Sound,SoundEx}`, `AUDIO.C::PlaySE` and
`include/psxsdk/libsnd.h` were reviewed read-only at the recorded revision.
They provide sound-bank/position/SDK ABI context. T2 removes T1's voice-suppression
gates and changes listener, distance, panning, cooldown and voice allocation;
those algorithms come from JP instructions, not an unverified T1 copy.
PC `crates/tenchu-core/src/tenchu2/audio.rs::{Listener::parameters,Audio::play}`
corroborates T2's common cases. JP instructions establish pointer-identity bypass,
negative IDs and level fields, halfword wrapping, unnormalized packed direction,
SDK error effects and precise operation order. Private JP exports seed review only.

The positional helper's VECTOR delta and cached listener pointer reproduce its
48-byte frame and loads. Playback's four observed stack words are represented
as named total/attenuation/left/right levels. Its scalar first holds direction
then the SDK voice result, reproducing allocation and two signed conversions.
These are readable reconstruction choices, not recovered T2 local names/types
from debug symbols. No padding, forced reloads or compiler exceptions are used.
The depth global at `8008ea98` is the existing ModelDepthLimit used by projection;
no duplicate sound-range global is invented. Rumble's parameters are now named
strength and duration from their proven motor/tick scaling.

`tools/check_audio.py` reuses the private `audio-oracle.py` record layout and
`jp-audio-oracle.jsonl` read-only. It carries voice slots, per-program ticks,
ambient state and RNG across all 8,000 saved operations, resetting at the same
run boundaries. The ambient caller remains original instructions; its passing
records do not count as new source recovery. SDK key-on/off is the explicit
output boundary. Existing bounded leading-zero GTE support executes the real
SquareRoot0, while ratan2 and rsin execute directly. Rumble calls the matching
SetPadVibration body and compares port buffers, timers and disabled behavior.

Owned cases add SDK failure returns, signed cooldown/slot wrap, volume scaling,
voice-bank high bits, null/same/equal-position distinctions, spatial limits,
squared-sum overflow and full call order. INT_MIN X/Z differences reach the
original ratan2 divide-by-zero traps before playback. The fixture checks those
exact instructions and unchanged audio state instead of silently normalizing
the input. No assets, generated outputs or records are committed. Hardware
sound/vibration and ordinary play are outside this instruction-level evidence.


## Damage controller and stealth eligibility (2026-11-15)

`src/game.exe/actor_damage.c` reconstructs JP `800202bc..80021de8` and its
30-word table at `800122b4`, exactly. `actor_stealth.c` reconstructs
`800200d4..80020150`, exactly. T1 `src/main.exe/MOTION.C::DamageControl` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed read-only for behavior
and naming context. T2 changes hit dispatch, thresholds, parrying, scaling,
death and mission effects substantially; this is not a relocated T1 body.
PC `crates/tenchu-core/src/tenchu2/control/damage.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborates common-case algorithms.
Its optional gameplay modifiers and runtime architecture are not imported.
The existing private `jp-game/c/800202bc.c` and `800200d4.c` are analysis seeds.
JP instructions, callers and the retail jump table determine the final source.

The working short holds inventory indices, ray subdivision steps and parry
results in different phases. Preserving that lifetime, the source switch order,
inline revival branches and branch-local action/speed pairs reproduces the
88-byte frame and every instruction using the standard compiler profile.
Compound yaw assignments in movement arguments reproduce both store order and
register allocation. No padding, volatile accesses, barriers or compiler
exceptions are introduced. Names and local types are reconstructed; no T2
debug symbols are claimed.

AttackDefinition.power is byte 2, MissionStatistics.drain_attacks is byte 8,
and the armor flags are read with LBU from save offset `0x7be`. All layouts
retain their prior size and offsets. DamageFocusActor (`8008e7fc`) is distinct
from TrackedActor (`8008e7dc`). DamageDeathMusicPath (`80012294`) duplicates the
physics path's contents at a distinct address. ShowActorHealth (`80062264`)
consumes the supplied Actor * and registers it in its display slots; the call
is not a no-argument current-actor operation. Other new bindings are reviewed
caller/callee ABI boundaries, not additional recovered source bodies.

`tools/check_actor_damage.py` adapts the existing private `damage-oracle.py`
layout and reads `jp-damage-oracle.jsonl`, `jp-attacks.bin`, character/motion
metadata and disc MCDs in place. It shares the established motion and terrain
loaders, executes real motion selection, terrain, direction, velocity and RNG,
and preserves the oracle's supplied root-publication, effect, audio/vibration,
defeat, tangent and model-world-point boundaries. Additional traces check
previously omitted call arguments, including health-display identity and the
death-music path. Full retained buffers, collision/terrain state, saved registers,
RNG counts and saved expected records are compared for all 41,400 operations.

Owned cases add 2,048 eligibility checks and 408 damage cases covering signed
gates, item timing, short ray deltas, parry angle boundaries and failed motion
selection, skill remainder, armor and power edges, resurrection/defeat order,
drain-counter and story-total wrap, self-hit pointer identity, action precedence,
death tracks, blood suppression and map-19 inventory wrapping/sound counts.
Private records/assets and generated analysis stay outside Git. These fixtures
do not establish effect internals, hardware feedback or ordinary-play completion.


## AI assignment and controller entries (2026-11-15)

`actor_thinking_setup.c`, `actor_player_input.c` and `actor_stationary.c`
recover JP `8002fb20..8002fce4`, `800328c4..8003292c` and
`80033160..80033168` exactly, with the 18-word mission table at `8001299c`.
T1 `src/main.exe/THINK.C::{SetupThinkFunction,ThinkBasicNone,ThinkBasicHuman1,
ThinkBasicHuman2}` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed
read-only. It provides four-phase AI and controller ABI context; T2 replaces
the four direct-index tables with a single scanned registry and adds mission/
difficulty overrides. T1's extra player-one filtering is absent in these T2
entry points and is not imported.

PC `crates/tenchu-core/src/tenchu2/ai.rs::{Program::from_code,Programs::assign}`
at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborates the code mapping and
nine override missions. Its error-handling/runtime architecture is not copied;
the C source retains retail's unbounded table search and partial assignment for
modes 0..2. The private `jp-game/c/8002fb20.c` is an analysis seed. Retail
instructions and callers establish the return conversions and pointer offsets.
The reconstructed ActorThinkingFunction type returns short; no T2 debug-symbol
or original identifier claim is made. The registry itself remains original data.

`tools/check_actor_thinking.py` reuses private `ai-oracle.py`'s 31,104 records
from `jp-ai-oracle.tsv`. It executes real RNG and compares complete thinking
buffers, callback identities, retained slots, globals, seed/call order and saved
registers. Its 1,848 owned cases add signed map/difficulty boundaries, high input
bits and both GameDifficulty-3 RNG outcomes. The 66 controller cases run the existing
matching GetPadInput, checking selected-port writes, signed output, axes and
retained actor/history/other-port bytes. Disabled and stationary programs remain
distinct addresses despite identical instructions. All records and binary data
remain private; nontrivial AI bodies and ordinary play require further work.

## Idle AI, steering and watch input

`src/game.exe/actor_{movement_input,item_input,look_around,wander,sleep,watch}.c`
reconstructs JP GAME.EXE `80031e74..80032068`, `80032a88..80032aa0`,
`80032b54..80033160`, `80033168..80033394` and `80033fd8..8003419c`.
The six functions compile byte-for-byte with the standard pinned toolchain:
3,080 text bytes, no new rodata. Names and thinking-field labels describe the
verified T2 behavior; they are not debug-symbol discoveries. The registration
table, dispatcher and these callees establish callback identities and offsets.

T1 `src/main.exe/THINK.C::{GotoPosition,Think1random,Think1watch,Think1sleep}`
and `UPDATE_IDLE_LOOK_PAD`, at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
were reviewed read-only. GotoPosition supplies the useful cached-height early
return/control-flow comparison, verified against JP instructions. T2 changes
turn/forward tolerances, replaces immediate terrain probes with cached flank
heights, and derives packed sidestep durations from turn speed. Its idle and
sleep state machines differ substantially from T1. T1 timing/constants and
sleep-input synthesis are not imported.

PC `crates/tenchu-core/src/tenchu2/ai/{sentry,sleep,wander,behavior}.rs` and
`ai.rs`, at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e`, corroborate T2
timers, program identities and transitions. These are behavior references;
the C retains retail shared state, byte/halfword wrapping, short-circuit RNG,
division traps, failed-action behavior and VECTOR padding. Optional PC profiles
and Rust error handling are not copied. The unchanged research/viewer revisions
remain `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511` and
`677cdc1f37710eec17b0479e7714dc3be09f2003`.

`tools/check_actor_idle.py` adapts the existing private `sentry-oracle.py`,
`idle-oracle.py` and `sleep-oracle.py` (including the latter's setup from
`stealth-oracle.py`). It replays `jp-sentry-oracle.tsv` (320,000 persistent
updates), the wandering/steering portions of `jp-idle-oracle.jsonl` (20,000 each),
and `jp-sleep-oracle.jsonl` (25,400). Its 2,992 owned cases add signed boundaries,
timer wrapping, preserved fields, notice bearing, item selection and zero-turn
traps. Sentry/idle action changes are supplied as in their saved oracle; private
sleep runs real action/motion selection with supplied tangent/contact boundaries.
RNG, direction, steering and item-input code execute directly. The shared
`load_actor_motions` loader checks the original data-module identity and reuses
the private character/clip metadata. Complete retained actor/thinking/context and
sleep model/control buffers, RNG/call traces and saved registers are compared.
The unrecovered forced-input dispatcher fragment is explicitly skipped. No
records, assets or generated analysis enter Git; this is instruction evidence,
not ordinary-play validation or complete AI recovery.

## Patrol route input and program wrapper

`src/game.exe/actor_patrol_input.c` matches JP `800322ac..800327a8` (1,276
bytes); `actor_patrol.c` matches `80033850..80033928` (216). Retail accesses
establish the inline eight-byte ActorPatrol at actor +0xd8, twelve-byte waypoint
stride, byte turn code and signed wait/index fields. The argument actor supplies
route, action, health and position, while later steering/turns use current-actor
globals; that distinction is retained. The patrol wrapper's discarded
SquareRoot0 result is not grounds for removing the call.

T1 `src/main.exe/HUMAN.C::ControlTraceLine`, `THINK.C::Think1trace` and
`game_types.h::{TraceLine,TracePoint}` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were inspected read-only. The
route-record structure and point-coordinate idiom are useful candidates, but
T2 replaces range/pad semantics with turn/pause, embeds the route state and adds
taunts, pauses, cached terrain avoidance and turn-duration arithmetic. T1's
count direction, arrival ranges and pad synthesis are not imported. PC
`crates/tenchu-core/src/tenchu2/ai/patrol.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborates those T2 semantics;
its owned-route construction and error handling are not copied into the C.

`tools/check_actor_patrol.py` adapts private `patrol-oracle.py` and replays all
100,000 `jp-patrol-oracle.tsv` records, retaining route index/wait, turn ticks,
input and RNG between ticks. The existing `Machine` SquareRoot0/GTE hook and
idle fixture context are reused; direction, square root and RNG run directly.
Action changes remain supplied as in the saved oracle. Its 1,214 owned cases
check empty/frozen routes, RNG before timers, signed wait/index wrapping, byte
turn counts, low-byte waypoint codes, route/current-context separation, distance
cutoffs, terrain/blocked gates, wrapper action order and three division traps.
Complete actor/thinking/context buffers, preserved waypoint bytes, RNG/action
traces, square-root arguments and saved registers are compared. These checks
establish instruction behavior, not ordinary play; private records/assets and
generated analysis remain outside Git.

## Alert timers, radar value and victory draft

`src/game.exe/actor_alert_damage.c` and `actor_alert.c` reconstruct JP
`80031574..80031684` (72 and 200 text bytes); `actor_radar.c` reconstructs
`80032204..800322ac` (168). All text and the compiler's six-byte automatic-array
initializer at `8008e850` match. The separate alert table at `8008e840` remains
original data; unchecked indexing and local-copy padding are preserved. New
build/matcher `.sdata` ownership counts only the emitted six bytes, without
credit for trailing padding or raw tables.

`nonmatching/game.exe/actor_victory.c` reconstructs `8003292c..80032a88`.
All 348 emitted bytes match except the four stack-frame/RA-slot instructions:
retail reserves 32 bytes, the draft 24. Its early returns and signed flags test
are supported by retail branches and opcodes. It is not part of source coverage.
The private `jp-game/c/8003292c.c` supplied an analysis seed, verified against
the original instructions and registered callback.

T1 `src/main.exe/THINK.C::reset_alert_duration` and
`INFOVIEW.C::PutStrain` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`
were reviewed read-only. They corroborate alert-duration and radar concepts but
use different globals, constants and presentation structure. T2's separate
range-parameter helper, return sentinels, two duration tables and exact signed
arithmetic come from its own instructions. PC
`crates/tenchu-core/src/tenchu2/ai/status.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` is a behavior reference;
its bounds validation and owned-state structure are not copied.

The PC frontend's difficulty labels are not authoritative: retail loader
`8002f6f4` stores `3 - *(unsigned char *)0x80010009` in `0x8008e82e`.
This contradicts assuming the saved option and gameplay value share an order.
Earlier notes now use numeric GameDifficulty values pending menu-label review.

`tools/check_actor_status.py` adapts private `status-oracle.py` and its inherited
setup from `stealth-oracle.py`/`combat-oracle.py`. It replays 10,000 records each
for alert reset, alert raising, radar and victory from `jp-status-oracle.jsonl`;
20,000 dispatcher fragments are excluded. Another 2,660 owned cases compare
signed bounds, unchecked table indices, six-byte stack copy/padding, timers,
behavior/phase transitions, preserved actor/thinking/global state and saved
registers. RNG executes directly; victory action changes retain the saved
oracle's supplied boundary. The victory draft is separately linked and injected
only into the rebuilt fixture machine. No captured data or generated code is
committed; the checks establish instruction behavior, not ordinary play.

## AI movement, notice and command helpers

`move_vector.c`, `actor_notice_position.c`, `actor_move_flat.c`, `actor_range.c`
and `actor_command_input.c` reconstruct JP `8002f374..8002f428`,
`80031684..80031748` and `800327a8..8003280c`: five complete functions and
476 matching text bytes. Their names are descriptive, not T2 debug symbols.
The command wrapper's distinct tables at `80083410` and `800834b0` remain raw
data; recovered SetCommand and UpdatePadHistory supply their actual integration.

T1 `src/main.exe/HUMAN.C::GetMoveSpeed` and `THINK.C::ChasetoTarget` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed read-only. The
former corroborates fixed-point trig and the old yaw-first signature; T2 splits
unshifted long-vector, retained-Y short-vector and yaw-first zero-Y wrapper.
The chase analogy establishes intent, but T2 changes reach/blocked gates,
rotates a masked random half-circle into current yaw, narrows both components
before rotation and adds a forward-input override. T1's full-angle random
choice and forced-offset refresh are not imported.

`nonmatching/game.exe/actor_chase_input.c` reconstructs `80032068..80032204`
from original instructions, the private `jp-game/c/80032068.c` analysis seed,
and PC `crates/tenchu-core/src/tenchu2/ai/combat.rs::{Context::approach,Context::command}`
at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e`. Its twelve frame/saved-slot
instruction differences remain explicit, and its 412 bytes are excluded from
matching coverage. The chase VECTOR layout at thinking +0x34 is established
by retail loads/stores and the call to GetMoveVector, including retained pad.

`check_actor_ai_helpers.py` reuses the existing idle/thinking, geometry and pad
instruction fixtures. Its 930 owned cases cover signed narrowing/overflow,
retained vector padding, strict range limits, aliasing the notice input to its
output or updated alert globals, actual command-history integration and chase
cutoff/RNG/old-delta steering order. SDK trig, RNG, movement and pad routines
execute directly; full buffers, target separation, saved registers and call
arguments are compared. The chase draft is separately linked in the second
machine. No new raw-input framework, assets or recorded RAM are introduced;
ordinary play and complete dispatcher integration remain separate work.

## Complete sight routine draft

`nonmatching/game.exe/actor_sight.c` reconstructs JP `80031748..80031e74`.
The 1,836-byte draft differs only in 37 stack-relative instructions: its frame
is 104 bytes, retail's 120, with the same registers, branches and call operands.
Its source remains excluded from matching coverage. The private
`jp-game/c/80031748.c` was an analysis seed; every branch and access was reviewed
against original disassembly. Retail verifies the six-word ActorSightRanges at
`800c4b78` and thinking +0x0c as the observer's bearing from the player.

T1 `src/main.exe/HUMAN.C::SearchTarget` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies a useful algorithm
comparison: periodic sight, three range thresholds, ray scaling and recognition.
T2 changes the signature and layouts, distance overflow cutoff, vertical gates,
view angles, actor-specific notice distance, nearby cover, water/crouch eye
height, component narrowing and destination publication. T1's 500/300 ray limits,
900/450 angles and half crouch height are not imported. T2 scales short ray
components to at most 100 and uses quarter height for its crouched target.

PC `crates/tenchu-core/src/tenchu2/ai/sight.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborates ordinary T2
behavior. Its optional hidden/range-percent profiles and owned-state architecture
are not copied. Retail reads state/weapon/kind from CurrentActor in several
places while other fields come from the argument actor; the C keeps that
separation. The original short cast on FindNearbyCollision's result, signed
height interpretation, wraparound arithmetic and pre-narrowed ray are retained.

`tools/check_actor_sight.py` adapts private `sight-oracle.py` and replays all
34,500 `jp-sight-oracle.jsonl` records using the user's VOLUME.DAT/MCDs and the
existing `check_actor_physics.load_map` loader. It inherits the established
bounded SquareRoot0/GTE hook; direction, square root, ray stepping and terrain
height queries execute normally. Nearby cover is supplied as in the original
oracle. Its 243 owned cases add signed bounds, retained fields, null targets,
update cadence, separate current/argument actors, script/kind combinations,
water/crouch height, signed halving and the SDK ratan2 division trap at
`80070be0`. Isolated cases supply the ray result; the private replay does not.
Both machines compare complete retained buffers, globals, ray output/cache,
call arguments/order and saved registers. The draft is separately linked into
the rebuilt machine; recordings, assets and generated analysis remain private.

## Bait setup, idle restoration and corpse notice

`src/game.exe/actor_bait_setup.c` reconstructs JP `80032aa0..80032b54` from
original instructions. Both functions and all 180 bytes match. The retained
thinking pointer at +0x30 and signed placement index are verified at their
consumers. PC `crates/tenchu-assets/src/tenchu2/layout.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` documents the 24-byte actor records.
Retail `8002f6f4` loads forty records; `80039358` reads their kind, route,
thinking, yaw and position, then writes the runtime actor index at +0x14.
Those callers and the private `jp-game/c/8002f6f4.c`/`80039358.c` exports
corroborate ActorPlacement; export names alone do not establish its fields.

`nonmatching/game.exe/actor_corpse_notice.c` reconstructs `80033394..80033850`
using original disassembly and the private `jp-game/c/80033394.c` analysis seed.
Its 1,200 emitted bytes remain outside matching coverage: retail has 1,212 bytes,
a larger frame and additional saved-register/scheduling instructions.
T1 `src/main.exe/THINK.C::register_character_death` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` corroborates the one-observer scan,
recognition flags, terrain visibility and voice. T2 changes the scan/gate order,
distance dimensions/cutoff, view angle, eye height, ray scaling and follow-up
state writes. T1's 900-angle gate, horizontal distance and full-height eye are
not imported. PC `crates/tenchu-core/src/tenchu2/ai/corpses.rs` at the revision
above is a behavioral reference; its optional animated-position and second-ray
paths are not retail behavior and are not copied.

`tools/check_actor_notice.py` adapts private `corpse-oracle.py`, replaying all
32,200 `jp-corpse-oracle.jsonl` records against both original and separately
linked draft instructions. It reuses the existing sight/idle/GTE fixtures and
MCD loader. Direction, square root and terrain execute directly; private voice
and alert retain the original oracle's supplied boundaries. Owned cases run the
matching alert helper and add signed scan wrapping/division traps, strict SDK
distance boundaries, excluded actors, height/step narrowing, callback order and
full retained-field checks. Another 164 cases verify matching bait setup/restore,
including an extended registry entry to expose the retail unbounded scan.
No captures, assets or generated output are committed; these are not ordinary-play
records.

## Complete bait program draft

`nonmatching/game.exe/actor_bait.c` reconstructs JP `80033928..80033fd8`
directly from original instructions. Its 1,676 text bytes remain outside matching
coverage (retail 1,712); frame, register allocation and scheduling differ.
The null check, alert restore call, separate context writes and inline recognition
registry search were reviewed individually rather than combined into a generic
restore helper. Full destination VECTOR copies retain their fourth word.

T1 `src/main.exe/THINK.C::Think1target` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` corroborates the target-following
algorithm and nearby vertical fallback. T2 adds staggered perception, terrain
rays and mission-program restoration, changes the arrival threshold and uses
different target storage. PC `crates/tenchu-core/src/tenchu2/ai/bait.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` is a behavior reference; its
owned-state architecture and optional ignore-player/range profiles are not copied.

`tools/check_actor_bait.py` adapts private `bait-ai-oracle.py`, including its
`projectile-oracle.py`/`item-geometry-oracle.py` terrain setup, and replays all
3,000 `jp-bait-ai-oracle.jsonl` records. Movement/look callbacks retain the
saved oracle's supplied boundaries; terrain/direction/square root execute
normally through the existing sight fixture. The generator writes placement
mode at `base + slot * 12 + 4`, while retail restores from `base + slot * 24 + 4`.
Replay preserves those writes and their history; callback identities are compared
directly between original and draft, not inferred from the saved resume flag.
The 181 owned cases add actual callback/RNG integration, separate thinking
contexts, signed returns/heights, strict thresholds, squared-distance overflow,
short-ray narrowing, registry choices and complete retained-state checks.
Private assets/records and generated outputs stay outside Git; these fixtures
do not establish ordinary play.

## Alert programs, combo input and corpse reaction

`actor_investigate.c`, `actor_flee.c`, `actor_confusion.c` and
`actor_combo_input.c` reconstruct JP `8003419c..80034298`,
`80034590..800346f0`, `800346f0..80034838` and `80035740..80035874`.
All 1,240 bytes match under the normal compiler profile. The distinct empty
function at `80034838` is left unresolved and excluded. The private
`jp-game/c/800346f0.c` analysis seed was checked against every original branch;
other routines were recovered directly from their instructions.

T1 `src/main.exe/THINK.C::{Think2contact,Think3escape,SuccessionAttack}` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies useful comparisons for
forced turns, fleeing and chained attacks. T2 changes forced-turn durations,
visibility thresholds, context ownership and attack-edge suppression. T1's
fixed eight-tick investigation turn and 16500 escape range are not imported.
PC `crates/tenchu-core/src/tenchu2/ai/alert.rs` and
`ai/combat.rs::Context::combo` at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e`
corroborate normal behavior; their error handling and owned-state architecture
are not copied. The same revision's
`crates/tenchu-assets/src/tenchu2/weapons.rs::attacks` corroborates the combo
frame at offset four of each sixteen-byte attack record.

`nonmatching/game.exe/actor_corpse.c` reconstructs `80034298..80034590` from
retail disassembly and private `jp-game/c/80034298.c`. All differences in its
760 emitted bytes are 22 instructions involving the S0/S1/S2 allocation; the
32-byte frame and all other instructions match. PC
`ai/alert.rs::CorpseInvestigation::update` provides a behavior comparison, but
retail's byte phase, signed timer, full VECTOR copies and direct callback storage
remain explicit. No artificial register binding is introduced.

`tools/check_actor_alert_programs.py` adapts private `alert-oracle.py` and the
combo portion of `combat-oracle.py`, with the existing character/attack tables.
All 100,000 alert and 12,000 combo records pass. It reuses the idle/geometry
instruction machines, including real steering and RNG, and links the corpse
draft separately into the rebuilt machine. Action/voice/alert callbacks match
the saved oracle's supplied boundaries; owned corpse cases run the matching
alert helper. Its 1,290 owned cases cover signed range/cone/turn bounds, byte
timer wrapping, retained contexts, caller/callee integration, callback order,
RNG position, target/table retention and four retail break-7 paths. No recordings,
tables, assets or generated analysis enter Git, and no ordinary-play claim follows.

## Combat wrapper, items, home guard and flank

`actor_combat.c`, `actor_combat_items.c`, `actor_guard_home.c` and
`actor_flank.c` reconstruct JP `80034840..80034974`, `80035874..80035c28`,
`800350fc..800354e8` and `800354e8..80035740` from original instructions.
All 2,860 bytes match. Item selection also uses private `jp-game/c/80035874.c`
as an analysis seed; its short parameter is corroborated by compiler scheduling
and every original instruction. Tables at `80083684`, `8008369c`, `8008e85c`
and the phase halfword at `8008e85a` are checked against their retail accesses;
they remain preserved data, not claimed C ownership.

T1 `src/main.exe/THINK.C::{Think3attack,ItemUse,Think3area,Think3hitaway}` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies algorithm/name comparisons.
T2 changes item priority and health fraction, home taunt/engagement thresholds,
terrain gates, flanking and timer ownership; those differences are reconstructed
from T2, not replaced with T1 behavior. PC
`crates/tenchu-core/src/tenchu2/ai/combat.rs`, `ai/combat/tactics.rs` and
`crates/tenchu-assets/src/tenchu2/combat.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate behavior and table
addresses. Their owned-state architecture, errors and bounds checks are not copied.

`tools/check_actor_combat.py` adapts private `combat-oracle.py` and
`tactics-oracle.py` with the existing character/attack tables, reusing the
alert/idle/geometry instruction machines. Its 664 owned cases verify dispatch
and callback reloading, timer wrapping/saturation, attack edges, item priority,
RNG order, signed healing, five retail division traps, separate contexts,
retained buffers and saved registers. All 144,000 applicable saved JP records
pass: 102,000 call the four newly recovered functions; 42,000 exercise original
approach/ranged callers through their recovered helpers. Other weapon programs
also remain original callees. Action changes are supplied as in the saved oracle;
RNG, steering, combo/items, pad commands and mathematical SDK code run directly.
No private tables/records or generated output enter Git. Ordinary play is unproven.

## Complete combat approach

`src/game.exe/actor_approach.c` reconstructs JP `80034974..800350fc` from the
complete original instruction listing and private `jp-controllers/c/80034974.c`.
All 1,928 bytes match. The two five-element range rows match the original
`+0`/`+10` addressing; category 5's cross-row access and following sentinel read
remain unchecked. Only names/declarations are added for this still-original data.
The named guard/defend branches retain the shared original control flow.

T1 `src/main.exe/THINK.C::Think3attack` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` provides a related combat algorithm,
but T2's behavior is independently recovered. PC
`crates/tenchu-core/src/tenchu2/ai/combat/approach.rs` and its shared
`combat.rs` helpers at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e`
corroborate the gameplay decisions; direct memory contexts, decision-code stores,
short arithmetic and original RNG ordering are retained instead of copying that
port's architecture. The existing combat asset parser corroborates the overlapping
six-category reads; it does not justify bounding the retail indices.

`check_actor_combat.py --mode approach` passes 1,490 owned cases and all 30,000
existing JP tactics-oracle approach records. New checks distinguish the actor's
embedded motion from CurrentActorMotion, preserve chase early returns, exercise
close/far and facing thresholds, negative odd health, special actor kinds,
rotation overflow and selection of item 5 with zero stock. The full owned combat
suite passes 2,154 cases. The existing oracle's action boundary remains supplied;
chase/steering, RNG, combo/items and mathematical SDK code execute normally.
These instruction fixtures do not establish ordinary play or additional weapon
program recovery, and private assets/records remain outside Git.

## Ranged and dog combat

`actor_ranged.c` and `actor_dog.c` reconstruct JP `80037e70..800382e8` and
`800382e8..800383fc` from the complete original instruction listings. All
1,420 bytes match. Ranged also consults private `jp-controllers/c/80037e70.c`;
the exact dog entry is independently confirmed by the original unarmed call at
`8003698c`. The retained zero-phase bark branch is unreachable after its prior
unsigned <30 test; it is original code, not a newly invented behavior.

PC `crates/tenchu-core/src/tenchu2/ai/combat.rs::Ranged::update` and
`ai/combat/unarmed.rs::Dog::update` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate normal behavior.
T1's previously reviewed `THINK.C::Think3attack` provides only general ranged
context. T2 source is recovered independently, retaining diagnostic stores,
timer arithmetic, low-byte weapon ID, distinct attack/turn/item precedence and
the actual caller-owned forced-input gate. PC's combined dog-context check is
not imported into the separately recovered dog callee.

`check_actor_combat.py` reuses private `combat-oracle.py`, `tactics-oracle.py`
and `dog-oracle.py`. The last enters at unarmed `8003694c`, not directly at the
dog callee; all 40,000 such records are labeled `dog_caller`. Together with all
previous combat/tactics records, 184,000 pass. The 2,770 owned cases include
ranged boundary/RNG ordering, failed-extra-chance steering suppression, overwriting
chosen attacks, raw item choices, yaw/byte wrapping, direct dog early returns,
caller gating and the unreachable bark. The remaining melee bodies still run
original assembly. These instruction checks do not establish ordinary play.

`reference/game-functions.tsv` is reconciled with all matching C functions,
including 42 entries missing from earlier metadata updates. Every new entry/size
is checked against the exact linked ELF and its config/units.json source extent;
existing reviewed sizes and names agree. Only metadata is committed; generated
ELF/disassembly/inventory reports remain ignored.

## Heavy-weapon combat

`src/game.exe/actor_heavy.c` reconstructs the complete JP
`80037538..80037e70` from every original instruction and private
`jp-controllers/c/80037538.c`. All 2,360 bytes match. The local jump-input
value preserves the signed early return, and a captured thinking pointer groups
the retreat reset while the final decision-code store uses CurrentActorThinking.
These are ordinary state operations; no fixed registers or artificial frame
padding are introduced. The ten-frame remainder is explicitly short.

PC `crates/tenchu-core/src/tenchu2/ai/combat/heavy.rs` and the previously reviewed
shared `combat.rs` helpers at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e`
provide behavior comparisons. T2's original actor rotation pointer, separate
CurrentActorMotion jump gate, transient diagnostic stores, cached/actor flag
ownership and command/item ordering are recovered directly, rather than copying
the port's architecture or bounds handling. T1 combat remains only general
algorithm context; no T1 weapon-specific equivalence is asserted.

`check_actor_combat.py` adapts private `heavy-oracle.py`, entering the complete
heavy routine and replaying all 40,000 saved JP heavy records. Its 1,060 new
owned cases cover signed frame remainders, decision-cycle early returns,
engagement/reset thresholds, negative health, jump/guard/attack RNG, forced-input
gates, actor versus cached flags, actor versus global rotation, separate motion/
thinking records, command-history integration and an unchecked item-table trap
reached through heavy combat at difficulty zero. The existing private action
boundary is supplied; chase, steering, RNG, commands and item helpers execute
normally. No recordings or assets enter Git, and ordinary play remains unproven.

## Blade combat

`src/game.exe/actor_blade.c` reconstructs JP `80035c28..8003694c` from the
complete original instruction listing and private `jp-controllers/c/80035c28.c`.
All 3,364 bytes match. PC `crates/tenchu-core/src/tenchu2/ai/combat/blade.rs`
and shared `combat.rs` helpers at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e`
provide behavior comparisons. The code retains the original short return and
shared return path; no fixed registers, artificial padding or compiler-only
state is used. T1 combat supplies general context, not weapon-specific identity.

Recovered differences include the forced-input diagnostic store, unsigned action
range test, independent long-range chances, unchanged held attacks between
decision frames, direct item priority and the 0xf1 attack overriding a successful
item selection. Actor rotation and captured/global thinking accesses remain
distinct. The floor check can reject a command while still writing code 204.

`check_actor_combat.py` reuses private `blade-oracle.py` and passes all 40,000
existing JP blade records. Its 1,443 new owned cases reuse common melee boundaries
and add blade-specific item precedence, angle/range edges, action alignment,
early returns, retained padding/offsets, RNG order and the unchecked difficulty
-1 guard-division trap. The existing private action boundary remains supplied;
RNG, chase, steering, command history and item/combo helpers run directly. No
assets or records enter Git, and these checks do not establish ordinary play.

## Unarmed combat

`src/game.exe/actor_unarmed.c` reconstructs the complete JP
`8003694c..80037538` (3,052 matching bytes) from the original instruction
listing and private `jp-controllers/c/8003694c.c`. PC
`crates/tenchu-core/src/tenchu2/ai/combat/unarmed.rs` and shared `combat.rs`
helpers at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate behavior.
The inline guard chance and shared guard destination compile to the original
tail merging and thinking-pointer reload without explicit register controls.
T1 combat remains general context; no unverified weapon-specific equivalence
or port architecture is imported.

The reconstruction preserves the forced gate before dog delegation, delegation
before state gates, 2500/1000 combo limits, phase-zero frame/angle decisions,
short frame remainder, 300-degree-unit close attack threshold and timer wrapping.
Retreat preserves chase offsets and can overwrite item input with movement after
selecting the item. The 0xe9 attacks, direct item priority, command-history
effects, diagnostic stores and unsuppressed held attacks are retained.

The shared combat fixture adapts private `unarmed-oracle.py` and passes all
40,000 existing JP unarmed records. Its 1,361 new owned cases cover these gates,
thresholds, special attacks, separate rotation/thinking buffers, retained offsets,
negative frames, signed health comparisons and the unchanged difficulty-zero
item-division trap. Action/voice boundaries remain supplied; RNG, chase, steering,
commands, combo and item helpers execute directly. The existing dog-caller
records now enter recovered unarmed C too. No private assets/records enter Git;
instruction fixtures still do not establish ordinary play.

## Waiting and pursuit

`actor_wait.c` (`800383fc..80038844`, 1,096 bytes) and `actor_pursue.c`
(`80038844..80038ef0`, 1,708) reconstruct every original instruction, with
private `jp-controllers/c/800383fc.c` and `80038844.c` as analysis references.
Both match completely. `800387fc` is the wait function's internal cleanup path,
not a separate function; the existing oracle observes entry to it as `finished`.

PC `crates/tenchu-core/src/tenchu2/ai/search.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` supplies behavior comparisons.
T1 `src/main.exe/THINK.C::Think4abandon`, `Think4contact` and `Think4chase`
at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` provide algorithm context;
T2's extra counters, phase transitions, detours and flag width are recovered
independently. Its direct scalar state layout and original branch/return paths
are retained rather than importing the port's phase-enum architecture.

Waiting truncates cached flags to a signed halfword before writing them back,
while pursuit's recognition path preserves the upper bits. Search turns retain
byte wrapping, post-increment thresholds and zero-turn division traps. Pursuit
checks X before Z with signed-short detour distances, writes only coordinates
for a successful detour, and copies all four VECTOR words from the actor's own
position pointer when both detours fail. This differs from the shared position
pointer used for its distance and detour arithmetic. The shared counter path
keeps arrival's reset followed by increment, and a transition to phase 4 still
executes the phase-3 look logic for that tick.

`check_actor_search.py` reuses the existing alert/idle fixture, MCD loader and
`HeightMachine.normal` SDK GTE hook. All 41,400 private `jp-search-oracle.jsonl`
records pass across 23 maps (13,800 wait, 27,600 pursuit), following
`search-oracle.py` with supplied action requests and real terrain/RNG/steering.
Its 1,272 owned cases cover visibility/flags, boss alerts, alignment timeout,
search timers, signed turns, all six reachable turn-division traps, separate
thinking/rotation/position buffers, X/Z ordering, short detour truncation,
retained padding, arrival timers and real flat-map traversal. Supplied traversal
results isolate selected branch edges; private replay always executes terrain.
Terrain traversal still runs original assembly and has a separately verified
nonmatching draft. No records or assets enter Git, and ordinary play remains
unproven.


## Complete AI dispatcher

`src/game.exe/actor_input.c` reconstructs all 6,288 bytes of JP
`8002fce4..80031574` from the original instruction listing, checked against
private `jp-controllers/c/8002fce4.c`. T1
`src/main.exe/THINK.C::StateTransition` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies phase, perception and
terrain-avoidance algorithm context. PC `tenchu2/ai/behavior.rs` and
`tenchu2/ai/perception.rs` under `crates/tenchu-core/src` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate behavior. No port
architecture or speculative T1 identity is imported; the T2 state and original
ABI, operation order and branches are recovered directly.

The code preserves early returns without flag commit, local-alert actor target
refresh, signed health/max-health comparisons, unbounded halfword timer wrapping,
script/alert visibility gates, all four program phases, detection filtering and
byte wrapping, copied VECTOR padding, signed forced-input underflow, dodge RNG,
terrain/height restrictions, state-4 movement and final radar/flag/pad order.
The high-step jump condition compares a relative terrain height with the target's
absolute Y, as the original instructions do. Signed switch/input types and local
thinking scopes retain the original compiler's tail merging without fixed
registers, padding or compiler-only data. The two phase recognition branches
share their compiled notification tail. Save-state offset `7e8` and thinking
offsets `12/14/16/20` now have verified field names. Globals `8008e848/84c`
remain intentionally unnamed beyond their addresses; only their reset is reviewed.

`check_actor_input.py` adapts the existing private `entry-oracle.py`,
`behavior-oracle.py`, `runtime-oracle.py` and the two dispatcher fragments in
`status-oracle.py`. It reuses `ThinkingMachine` ABI/RNG checks, the MCD loader
and bounded SDK math hooks. All 50,000 JP entry records, 48,000 persistent
behavior steps, 20,000 status fragments and 12,000 four-actor runtime steps pass.
The last set is 48,000 complete AI calls over maps 1/3/9/12/20. The runtime
instruction budget retains the oracle's two-million-instruction limit. Entry
records supply their original callback/sight/find/sample boundaries; behavior
records execute the original programs and terrain between the original fragment
addresses. Runtime records execute the full dispatcher and helpers with only
controller reads and action/voice requests supplied. All saved expected fields,
RNG counts/seeds, ordered calls and terrain cache identities are compared.

The 257 owned cases exercise the complete function, including flag-commit scope,
forced-input signed underflow, notice validity after timer 1, detection overflow,
terrain and jump boundaries, state-4 direction, special target cadence and the
original difficulty -1 division trap. No private records or game content enter
Git. Some helper C drafts still have compiler differences and therefore remain
original assembly in the matching image. These instruction records are not
ordinary-play or full-game validation.


## Player distance and surroundings sampling

`actor_player_distance.c` recovers JP `8003280c..800328c4` (184 bytes), and
`actor_surroundings.c` recovers `8003a2ac..8003a44c` (416), from their complete
original instruction listings and private `jp-controllers/c` exports. Both match
exactly. PC `crates/tenchu-core/src/tenchu2/ai/navigation.rs::Surroundings::sample`
at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` supplies behavioral context;
T1 `THINK.C::StateTransition` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`
contains the predecessor's forward/backward probes. T2's alternating side probes
and separate helper are independently verified. The ActorThinking arrays at
`10` (four halfword materials) and `1c` (four word heights) retain their original
layout with named ahead/behind/left/right indices; all prior consumers still
compile byte-identically.

The player distance routine uses the argument actor and PlayerActor positions,
not the current-actor context; only horizontal components have the 32767 bound.
Wrapped INT_MIN absolute values and wrapped square sums remain unchanged.
Sampling uses global contexts, a signed-short distance and tick parity. It
queries the positive offset first, preserves the missing-height sentinel,
subtracts 2000 otherwise and reads each query's material before the next query.
The untouched axis pair remains intact, including across ticks.

`check_actor_navigation.py` reuses `InputMachine`, the SDK math fixture and MCD
loader. Its 726 distance cases verify bounds, wraparound, SDK sqrt inputs and
read-only buffers. Its 336 sample cases verify argument narrowing, axis/order,
wrapped world coordinates and returned heights, per-query materials, distinct
actor/global buffers and complete thinking-buffer preservation outside the
selected slots. Height results are supplied only for those isolated checks.
The complete existing `jp-navigation-oracle.jsonl`, following `navigation-oracle.py`,
passes 13,800 full sampler calls and 23,000 final-dispatcher fragments across
23 maps with actual terrain. The existing complete AI/entry/behavior/status
corpus also passes again through these new sources. No records or assets enter
Git, and these are instruction checks rather than ordinary-play evidence.


## Normal standing and movement controller

`src/game.exe/actor_normal.c` reconstructs JP `800238a4..80023f98` (1,780 bytes)
and its five-entry jump table at `80012384` from the complete retail listing,
checked against private `jp-controllers/c/800238a4.c`. T1
`src/main.exe/MOTION.C::ActNORMAL` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` provides predecessor naming/algorithm
context; JP differences are recovered directly. PC
`crates/tenchu-core/src/tenchu2/control/standing.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborates behavior without importing
its architecture. The status helper and jump/attack/item starters have reviewed
callee addresses and prototypes; their original assembly remains in the image.

Forward turning narrows its player-specific half-speed before signed promotion;
backward turning doubles in full width before the yaw store narrows. The ledge
test temporarily decrements global Y and replaces terrain height with the actor's
signed height, restoring only after failure. The source retains the hidden map-8
trigger, negative-coordinate truncation, full-word `HiddenMissionCode` write,
footstep material fallthrough, per-map RNG and final input/splash order. The
entire function/table matches the ordinary compiler profile.

`check_actor_standing.py` adapts private `standing-oracle.py` and
`jp-standing-oracle.jsonl`, reusing `ThinkingMachine` for register/stack ABI and
RNG checks. All 20,000 normal records pass. It supplies the same action requests,
ledge/surface results, root/presentation and status-side-effect calls as the
existing oracle, while executing actual status, pad commands, velocity math and
RNG. The 549 owned cases check arithmetic limits, prioritized button combinations,
status-return narrowing, ledge restoration, whole-buffer preservation, trigger
coordinate boundaries and command history consumption. Ready replay is supported
for the subsequent recovery, but its original assembly is not counted as C.
No private records/assets are committed, and instruction replay is not ordinary
play or complete-game evidence.


## Controller status effects

`actor_control_status.c` reconstructs all 944 bytes of JP
`8001fd24..800200d4` from the complete instruction listing and private
`jp-controllers/c/8001fd24.c`. PC
`crates/tenchu-core/src/tenchu2/control.rs::Actor::update_status` and
`tenchu2/actor/flags.rs` at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` provide
behavior/flag naming context; the port's optional invulnerability behavior is
not imported. T2's branches, halfword arithmetic, call order and returned status
code are recovered directly. There is no inferred original T1 symbol identity.

The handler distinguishes the disabled player from disabled NPCs, processes
burning before poison/confusion, applies poison only at its original animation
gate, and preserves wrapped subtraction before testing health. It records death,
chooses XA music or a voice, then displays NPC health before the action-change
notification. Confusion can clear its flag and return zero after changing the
action. Kind-specific overrides and status clearing require an action change;
the original health/material-based death-action choices remain intact.

`check_actor_standing.py` adds 2,435 direct status cases to its 1,175 controller
cases and replays all 40,000 existing JP standing/ready records through matching
status C. Checks include all byte-valued actor kinds, signed health wrap, poison
skill/RNG thresholds, exact zero/nonzero returns, unchanged-action suppression,
attack-state loop exceptions, the complete saved actor/model state and ABI, RNG
seed/count, and ordered notification arguments (including victim/killer and XA
archive/tracks). The existing presentation/notification/action boundaries remain
supplied as in `standing-oracle.py`. No records or assets are committed, and no
ordinary-play claim follows from these instruction checks.


## Ready, guard, dash and carrying controller

`src/game.exe/actor_ready.c` recovers JP `80023f98..80024b40` (2,984 bytes)
and the 33-entry jump table at `8001239c`. Evidence is the complete original
listing and private `jp-controllers/c/80023f98.c`, checked against PC
`crates/tenchu-core/src/tenchu2/control/standing.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e`. T1's previously reviewed
`MOTION.C::ActNORMAL` supplies predecessor context; ready's T2-specific
commands, guards, dashes, carrying, hidden trigger and draw restrictions are
recovered from JP instructions, without importing port architecture.

The standing/crouching/jumping command data is laid out as three groups of five
16-byte entries at `80083410`, `80083460` and `800834b0`, ending before the
state-handler table at `80083500`. Each has its own `-1` terminator; jumping
has two zero-filled unused slots. `ActorCommandTables[3][5]` gives the compiler
the same proven base for the ready fallback's `+0xa0` access. All existing
source users remain byte-identical. `SpawnActorStepDust` (`8003db48`) receives
global VECTOR/SVECTOR pointers and an untruncated word mode, corroborated by
its original parameter uses; its implementation is not yet recovered.

The ready controller preserves command consumption before filtering, half-speed
forward turning for NPCs too, guard/dash early returns, motion mutations visible
after a jump request, armed-only dash attacks, carrying loop transitions, ten
ordered item-15 requests to the player's target, and draw cancellation for kind
2 and kind 0 after sequence 93. Status/material codes retain signed-short
promotion, and command checks preserve the original call/assignment order under
the unchanged compiler profile. The aligned history-pair word check matches
retail's double-guard test.

The existing `check_actor_standing.py` now checks all 40,000 private JP records
and 1,175 owned cases, including untouched actor/model bytes, register ABI,
command fallback consumption, negative/overflowing turns, dash call order and
changed motion state, carry effects/arguments, hidden trigger boundaries and
sequence-specific draw restrictions. It preserves `standing-oracle.py`'s supplied
action/ledge/presentation boundaries; original status processing and matching
command/velocity/recovery code execute directly. No game data or records enter
Git. This remains instruction-level evidence rather than ordinary play.


## Crouching controls

`src/game.exe/actor_crouch.c` reconstructs JP `80024b40..80025440` and the
33-entry jump table at `80012424` from the full original listing and private
`jp-controllers/c/80024b40.c`. PC `tenchu2/control/crouch.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` supplies behavioral context. T1
`src/main.exe/MOTION.C::ActSQUAT` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` is reviewed as predecessor context;
its turning, backflip timing and action selection differ, so no original-symbol
identity or source equivalence is asserted. Optional PC gameplay rules are not
imported. All 2,304 text bytes and 132 table bytes match the default profile.

Looting preserves frame/cone gates, command bypass, character-stock locks,
item-15 exemption, half-quantity loss, byte addition and corpse search marking.
The shared scalar temporary holds item indices and later the forward floor
height. Slope branches retain full-width endpoint subtraction, truncating signed
division and original traps; common arithmetic tails are compiler-generated.
Roll completion, root rotation, signed dimensions and movement/input priority
remain unchanged. In particular, a missing height does not suppress the following
current-node material read, and guard prevents directional stop/clearing.

Reviewed callee instructions establish `GetVectorDifference` (`8002f5c4`) as
end-minus-start into static VECTOR storage at `800c3c48`, leaving padding alone;
`TryEnterCurrentActorWall` (`800227d8`) returns a TerrainProbe pointer or null;
`StartCurrentActorCarry` (`80020150`) links player/body targets; and
`NotifyItemPickup` (`80051bb0`) returns a full-width four-slot notification index.
These names are descriptive, and the helpers are still original assembly in
this increment. No T1 debug-symbol identity is inferred.

`check_actor_crouch.py` adapts private `crouch-oracle.py` and
`jp-crouch-oracle.jsonl`, reusing `InputMachine`/`ThinkingMachine`, SDK math hooks
and `check_actor_physics.load_map`. All 13,800 crouch, 3,450 wall and 3,450 carry
records pass on original and rebuilt images across 23 JP maps. Root/voice/splash/
sound/pickup/rumble calls, target search and attack/item requests retain the saved
oracle's supplied behavior. Wall/carry helpers, command recognition, recovery,
terrain and velocity execute directly. This does not count wall/carry as C yet.

The 1,283 owned cases supply terrain and wall results to check arithmetic, query
order, full returns, branch priority and untouched actor/model/stock buffers.
They cover all 20 loot slots and three stock banks, quantity and byte-wrap edges,
blend subtraction, the exact facing cone, command consumption/bypass, turn/yaw
extremes, signed width/height, material transitions after a missing query,
full-width slope spans and both zero-denominator branches, roll/root/attack order,
full-pointer wall success and splash suppression. Every original/rebuilt call
checks saved-register/stack ABI. Assets and private records stay outside Git;
these fixtures are not ordinary-play evidence.


## Carry, wall entry and crouch support helpers

`actor_carry.c` (`80020150..800202bc`, 364 bytes) and `actor_wall_enter.c`
(`800227d8..80022998`, 448) are recovered from the complete original listings,
private `jp-controllers/c/80020150.c` and `800227d8.c`, and PC
`tenchu2/control/crouch.rs::{can_carry,enter_wall}` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e`. The model-part parent field is
corroborated by the existing reviewed `ModelInstance`/`GsCOORDINATE2` layout.
All code matches under the ordinary compiler profile; names remain descriptive.

Carry checks parts starting at one, leaves root-parent validity unchecked, and
uses signed model part counts. The actor must be the player, and a stationary
corpse must satisfy the original type, weapon, health, motion-loop and state
gates. The paired target pointers are assigned after the rumble request.
Wall entry uses static `ActorWallProbe` at `800c2fe8`, disregards ProbeTerrain's
return value, and can return that pointer without requesting a new action.
The width-plus-100 parameter narrows to short before velocity calculation;
its -32768 negation remains narrowed before subtracting the result from position.
The -1 gate at `8008e828` is the AI's previously named ActorPreviousRadarValue;
this shared use is recorded without inventing another independent global.

`vector_difference.c` (`8002f5c4..8002f604`, 64 bytes) preserves ordered
end-minus-start component stores into `VectorDifference` at `800c3c48`, with
untouched padding and valid aliased input/result pointers. `item_notify.c`
(`80051bb0..80051c4c`, 156) preserves the four-entry queue at `800c6a20`.
Original insertion and following draw/expiry instructions verify its item/ticks
halfwords, negative-empty convention, oldest eviction and sixty-tick duration.
The inserted full-width argument narrows on storage, and the return is the
full-width slot index. Both functions are direct JP recoveries, not claimed
T1 source/symbol matches.

`check_actor_crouch.py` adds 312 direct carry, 441 wall, 100 vector and 40 queue
checks, reusing its established actor/ABI and scalar SDK fixture. Wall checks
supply terrain results while checking ordered query arguments and the original
output buffer despite a different returned probe pointer. Carry checks include
all 256 target kinds, root/non-root omissions, signed model counts and full
terrain step words. Utility checks include signed arithmetic limits, static-
result aliases, padding, full-queue eviction and narrowed inserted IDs.
All existing 1,283 crouch cases and all 20,700 private JP crouch/wall/carry records
pass again. Private replay uses actual terrain and recovered carry/wall logic;
target, action and presentation boundaries remain those of the saved oracle.
Notification insertion is executed directly in its owned cases, while private
replay retains the original notification stub. No ordinary-play claim is made.


## Jump initiation

`src/game.exe/actor_jump_start.c` recovers the complete JP starter at
`80022de4..80023010` (556 bytes), using original instructions and private
`jp-controllers/c/80022de4.c`. PC `tenchu2/control/entry.rs::jump_input` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborates behavior. T2 command,
request, fallback and velocity semantics are verified directly; no original T1
symbol identity is asserted. The default compiler profile matches every byte.

The source retains the pre-root request snapshot, priority of flip/dash/forward/
back/right/left/neutral, signed halfword speed locals and selector-result tests,
command consumption before filtering, and failure-path request restoration.
ChangeCurrentActorAction does not write the requested-action global, so successful
neutral fallback can coexist with the original directional request and velocity.
An unchanged request only suppresses movement/effects on the original failure
path. Vertical velocity, unrelated actor/model fields and action-speed mode are
preserved; dash voices precede the height/water-flag splash check.

`check_actor_start.py` reuses `ThinkingMachine` and
`check_actor_actions.load_actor_motions`, including the hash-checked JP data module
and existing private motion headers. Its shared entry initialization follows the
retained `item-entry-oracle.py` setup. All 15,240 existing
`jp-jump-entry-oracle.jsonl` records pass on original and rebuilt images. Real
command and motion-selection logic executes; root commit, tangent generation,
weapon-contact reset and audio retain the prior supplied boundaries. Every saved
field is checked, and full actor/model/control/statistics buffers and ordered
calls agree between images.

The 530 owned cases add complete input precedence, rejected command consumption,
command flip failure, signed-selector return narrowing, special/ordinary fallback,
request-equality handling, yaw and height edges, player-only secondary voice,
water-flag gates, preserved Y/speed mode, buffer guards and register/stack ABI.
No assets, captured state or private records are committed. These checks do not
establish ordinary play or whole-game completion.


## Attack initiation and paired stealth setup

`nonmatching/game.exe/actor_attack_start.c` reconstructs the complete JP
`80023010..8002364c` from retail instructions and the saved
`jp-controllers/c/80023010.c` analysis. T1 `src/main.exe/MOTION.C::AttackControl`
at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplied comparison context, but
T2's seven variants, eligibility and paired setup differ and are verified from
T2. PC `tenchu2/control/entry.rs`, `control/stealth.rs` and
`tenchu-assets/src/tenchu2/registry/stealth.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate algorithms/data only;
their owned-state architecture is not imported.

Retail `8002cdd0..8002d060` independently verifies event frame, unsigned effect
and parameter fields and four-byte advancement. `800d7430` holds three groups
of seven event pointers in game/datamng; `80083540` holds the seven attacker/
victim action pairs. `8008e7f8` is the current event pointer, and `800c2ff8` saves
the full VECTOR including padding. Naming is descriptive, not recovered symbols.
The prototype uses real T2 actor/motion structures and the already verified
vulnerability, weapon, collision, motion, direction and defeat helpers.

The default profile emits 1,596 bytes with the original 32-byte frame. Eight
instructions differ only in A0/V1 allocation around the event-table lookup.
The signed-short variant and motion-action locals, full-width saved health and
ordered scalar operations reproduce the rest. This is a nonmatching draft and
adds no matching-C coverage; do not paper over the remaining difference with
register declarations, padding or exceptional compiler flags.

`check_actor_attack_start.py` extends the existing starter machine and uses the
hash-checked `check_actor_actions.load_actor_motions` loader. Its 30,480 private
`jp-attack-entry-oracle.jsonl` records retain the earlier shared entry setup,
including 93 calls stopped at the original internal stealth marker. These partial
records are not treated as complete stealth execution. Separately, the existing
`stealth-oracle.py` and its 5,176 `jp-stealth-oracle.jsonl` records initialize both
actors and replay the full starter through return. Motion selection and SDK
velocity execute directly; search, tangent, root, equipment, collision and kill
notifications retain the original supplied boundaries. Every saved field and
original/draft guarded actor/model/control/statistics/origin buffer agrees, as
do ordered call arguments and state at the paired-setup notifications.

The 3,072 owned normal cases isolate mode, direction, crouch/jump/dash precedence,
failed restoration to the motion action and signed selector replies. The 655
owned paired cases cover all 256 victim kinds, all variants/characters, strict
512/1536 thresholds and narrowed direction/vulnerability replies, map-12 and
boss-type restrictions, penalty underflow suppression, first-voice event skips,
signed health/height/blend and wrapped story damage. They also preserve draw
side effects before rejection, the attacker registry's scan past negative action
entries, full origin padding, untouched fields and returning-call ABI. No private
records, binaries or captured state are committed. Ordinary-play and whole-game
validation remain open.


## Item initiation, consumption and refund

`src/game.exe/actor_item_start.c` recovers the complete JP starter at
`8002364c..800238a4` (600 bytes) and its 84-byte dispatch table at `8001232c`.
`src/game.exe/item_refund.c` recovers `80051b78..80051bb0` (56 bytes). Both match
the default compiler profile. Original instructions and
`jp-controllers/c/8002364c.c` establish branches and widths. PC
`tenchu2/control/item.rs` and `tenchu2/inventory.rs` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate the behavior without
supplying architecture. The names are descriptive, not T2 debug symbols.

The consumption body at `80051aec..80051b78` corroborates actor `selected` at
`1a` and `active_item` at `1b`; the matching damage controller's drop call uses
the latter too. Refund copies active to selected and increments inventory only
when its high bit is clear, including incrementing grapple quantity. Consumption
retains grapple quantity but requires it to be nonzero. High-bit markers reject
silently; empty ordinary selections sound only when the actor is PlayerActor.
Indices below 128 are not range-checked against the twenty-one game slots.

`nonmatching/game.exe/item_consume.c` preserves that full behavior and the
140-byte/24-byte-frame extent, but five instructions differ: byte truncation
versus the original copy and associated V1/A1 allocation. It remains a draft,
outside matching-C coverage. No padding, fixed registers or exceptional flags
are used. The starter preserves full int consumption replies versus signed short
overlay replies and ignores the consume result after a successful overlay.
Selection is reread after the overlay; ordinary consumption occurs before action
selection and is not reversed on a failed ChangeCurrentActorAction. Default
item dispatch refunds quantity, with a separate unavailable cue for item 20.

`check_actor_item_start.py` reuses `StartMachine`, the hash-checked motion module
loader and all 25,400 existing `jp-item-entry-oracle.jsonl` records from
`item-entry-oracle.py` (5,080 consume, 20,320 entry). Actual motion and overlay
selection executes; tangent/contact/sound retain the prior supplied boundaries.
The second machine redirects consumption to the independently linked draft at
spare RAM, so the checks compare reconstructed consumption even though exact
GAME.EXE still retains the retail helper. Every saved field and full guarded
actor/model/control/statistics buffer and ordered call agrees.

The 3,072 owned inventory/refund and 1,764 starter cases check all 256 byte IDs,
rejection markers, unchecked lower indices, wrap, grapple's asymmetric consume/
refund behavior, script flag width and input edges, every action/refund branch,
selector failure without a refund, overlays without a new press, narrowed replies
and selection mutation during overlay. Complete return and saved-register ABI
are checked. Fixtures reserve the whole unchecked byte-index span and confirm
all other bytes stay unchanged. No game assets, private records or captured RAM
are committed. Ordinary-play and complete-game validation remain separate.


## Wall alignment, movement, items and release

`src/game.exe/actor_wall.c` recovers `80025440..80026100` (3,264 bytes), with
three C jump tables totaling 184 bytes at `800124ac..80012564`. Text, tables,
56-byte frame and saved registers match the default compiler profile. T1
`src/main.exe/MOTION.C::ActSTICKON` and `game_types.h::TCameraMode` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` provide algorithm/type evidence.
T2 instruction review and `jp-controllers/c/80025440.c` establish its changed
commands, item consumption, throw timing, corner rejection and release behavior.
PC `tenchu2/control/wall.rs`, `tenchu2/camera/follow.rs` and the existing private
`wall-oracle.py` at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate the
scalar behavior. No PC architecture or generated decompiler text is imported.

The partial camera enum names only normal and four reviewed wall views. T1's
mode numbering differs. T2 camera probes and wall item/action selection support
values 9/10 (wall views) and 11/12 (peek views). The enum declaration also restores
the retail switch tree under GCC 2.8.1; an ordinary integer type does not.
Existing C units remain byte-exact after the declaration change. Unknown camera
modes remain unnamed, and full-width default rejection versus signed-low-half
release checks are retained and tested.

Five item callees are given descriptive names and opaque pointer returns:
caltrops `80055084`, grenade `80055a8c`, smoke bomb `80057444`, poisoned rice
`80057b00` and sleeping bomb `80059c3c`. Their actor/direction inputs, returned
object pointers and item IDs are checked in their instructions and controller
exports. PC `docs/tenchu2-native.md` corroborates item IDs 5/6/10/11/18. Their
bodies remain unrecovered and are not included in C coverage.

`check_actor_wall.py` uses `ThinkingMachine` saved-register checks, the existing
bounded GTE normal hook, ledge actor setup, hash-checked motion module loader and
MCD relocation helper. It replays all 18,400 `jp-wall-oracle.jsonl` records across
23 maps. Terrain queries, command recognition, inventory, motion selection and
recovery execute directly. Root publication, audio, item spawning and spline
tangents retain the existing oracle's supplied boundaries. Every saved field,
shared starting clip key, complete guarded actor/model/control buffer and ordered
call agrees between the original image and the C-built image.

The 4,267 owned cases exercise all alignment mask entries and signed blend/yaw
edges, command/roll priority, slide direction combinations, corner release and
rollback after probe-side velocity mutation. They cover all byte-valued selected
items, quantity wrap and grapple's special refund, sound-side active selection
changes, full consumption return width, throw tick boundaries and signed duration,
short camera-mode release, short selector replies, and model replacement during
selection. Actual math runs inside both instruction paths. These checks do not
establish ordinary-play equivalence. No private records, assets or captured RAM
are committed.


## Jump descent, air steering, wall kicks and landing

`src/game.exe/actor_jump.c` recovers `800280cc..80028704` (1,592 bytes) with the
original 48-byte frame under the default compiler profile. T1
`src/main.exe/MOTION.C::ActJUMP` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies comparison context; T2 changes
its transition precedence, wall-kick eligibility, acceleration, terrain queries
and opposing-direction handling. T2 instructions and the existing
`jp-controllers/c/800280cc.c` establish those differences. PC
`tenchu2/control/jump.rs` at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e`
corroborates the scalar algorithm without supplying architecture. Names are
recovered descriptions, not T2 debug symbols.

The full controller retains signed short dimensions and velocities, wrapped
position rollback and velocity sums, the shift-versus-division distinction for
negative clip durations, and flip landing yaw on both actor and model. A failed
wall-kick attempt still suppresses attack and steering. Only signed-short -1
rejects action selection. The low half of terrain options is forced to one then
zero rather than restoring its old value; the high half is untouched. Probe
results and velocity are reread after voice/rumble callbacks. The final slope
query rereads post-attack state, divides the X span first, and preserves the
short-circuit Z check and original zero-divisor traps.

`check_actor_jump.py` reuses `ThinkingMachine` ABI checks, the existing bounded
normal GTE hook, ledge actor setup and MCD loader. All 13,800 records from
`jp-jump-oracle.jsonl` / `jump-oracle.py` pass across 23 maps. Real terrain and
SDK movement execute; action selection, attack, voice and rumble retain that
oracle's supplied boundaries. Every saved field, complete actor/model/control
buffer and ordered call agrees between original and rebuilt instructions.

The 1,775 owned cases cover signed duration/frame/height limits, wrapped X/Z
rollback, all directional combinations, joint steering limits, motion/request
distinction, wall-kick eligibility and precedence, blocked/failed requests,
full selector returns narrowed to short, signed probe dimensions, option
halfword writes, callback-side probe/velocity changes and post-attack slope
queries. Twelve cases stop at retail's X/Z zero-divisor trap instructions; the
other owned cases and all private records return and restore the saved-register
ABI. No private records, copyrighted assets or captured RAM are committed.
Instruction verification does not establish ordinary-play equivalence.


## Weapon transitions, landing, recovery and floor alignment

`src/game.exe/actor_transitions.c` recovers `80028704..800290d4` (2,512 bytes)
and its 64-byte table at `8001268c`. `src/game.exe/actor_floor.c` recovers
`8002d354..8002d4f8` (420 bytes). Text, table, stack frames and saved registers
match the default GCC 2.8.1 profile. T1 `src/main.exe/MOTION.C::ActSTATE` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies comparison context. T2 changes
weapon timing, fall thresholds, landing behavior and recovery actions; T1's
implementation cannot be transplanted. JP instruction review and the existing
`jp-controllers/c/80028704.c` / `8002d354.c` exports establish those differences.
PC `crates/tenchu-core/src/tenchu2/control/special.rs` and private
`special-oracle.py` at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate the
scalar algorithms. No PC architecture or generated decompiler text is imported.

The module table at `800d7484` consists of signed motion/frame pairs, ending
only at motion -1. The controller searches each draw/sheath path and uses signed
animation duration divided by three when absent. `CurrentInput` is signed short,
consistent with T1 dtPAD and the JP sign-extending bare load; the item selector
retains an explicit unsigned conversion before shifting. Existing recovered
units remain exact after that declaration correction.

`ItemObject` describes only the reviewed returned payload prefix: eight unknown
bytes followed by a ModelPart. The spit constructor `8005cf1c` allocates a body,
initializes the coordinate at body + 0x10, registers its collision at body + 0x66,
and returns body + 8. Thus the controller's signed index at payload + 0x5e is
`part.rotation.pad`. The constructor and landing-dust callee `8003ddec` are
named from instruction/caller review and their JP exports, but their bodies
remain retail and do not increase source coverage.

`check_actor_transitions.py` reuses ThinkingMachine's saved-register checks,
HeightMachine's bounded normal hook, ledge actor initialization, the hash-checked
motion-module loader and the existing MCD loader. It replays every saved
`jp-special-oracle.jsonl` record: 18,400 controller calls and 4,600 floor calls
across 23 maps. Actual terrain, movement, RNG, motion selection and recovery
instructions run in both images. Root publication, voice/rumble, equipment,
attack, dust/splash, health display, attachment lookup, projectile creation and
spline tangents retain the original oracle's supplied boundaries. Every saved
field, guarded actor/model/control buffer, collision owner, call sequence and
returning ABI agrees.

The 1,385 owned cases check table precedence and the exact sentinel, signed
duration division, weapon-side metadata/loop mutation, fall thresholds and
post-alignment reloads, short health wrap and post-display death selection,
signed height comparisons, blocked landing displacement and retained Z velocity.
They cover rumble-side frame/water/input changes, full-word camera modes,
requested-action voice selection, recovery priority, failed motion selection,
spit direction/ownership, both floor queries even when one fails, pitch bounds,
front priority and posed-root mutation between queries. No private records,
copyrighted assets or captured RAM are committed. These instruction checks do
not establish ordinary-play or complete-game equivalence.


## Item controls, grapple and medicine

`src/game.exe/actor_item.c` recovers `800290d4..8002a450` (4,988 bytes) and its
60-byte dispatch table at `800126cc`. `item_medicine.c` recovers full healing,
antidote and healing rice at `800559ec..80055a7c` (20 + 72 + 52 bytes). Text,
table, stack frames and saved registers match the default GCC 2.8.1 profile.
T1 `src/main.exe/MOTION.C::ActITEM` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` provides comparison context. T2 adds
many actions and changes timing, aiming, grapple and cancellation behavior;
the T1 body cannot be transplanted. JP instruction review and the existing
`jp-controllers/c/800290d4.c` export establish the controller behavior. The
medicine instructions and their existing exports establish healing arithmetic.

PC `crates/tenchu-core/src/tenchu2/control/item.rs`, `control/item/update.rs`
and the existing private `item-control-oracle.py` at
`bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate the scalar behavior.
No PC architecture or generated decompiler text is imported. All names are
descriptive recoveries, not T2 debug symbols. Item constructor/query prototypes
are supported by their callers and reviewed export/instruction boundaries;
their bodies remain retail except for the three medicine helpers. The adjacent
16-byte breath-restoration helper is not included in this recovery.

The camera routines at `80060314` and `80060ad0` corroborate the signed yaw
offset at `8008ebce`: it is added to the actor's Y rotation and receives the
left/right peek offsets. The private record's historical `pitch` field still
addresses this word for replay compatibility. `PreviousCameraMode` is a full
word. The controller copies the reviewed `ProjectionOrigin` SVECTOR on grapple
release, preserving its pad rather than assuming literal zero velocity.

`check_actor_item.py` reuses ThinkingMachine's saved-register checks,
HeightMachine's bounded normal hook, ledge actor initialization and the existing
hash-checked motion-module loader. All 50,800 records from
`jp-item-control-oracle.jsonl` pass across 127 actor kinds. Actual movement,
normalization, RNG, medicine, selection and recovery instructions execute in
both images. Root publication, tangents, sound/voice, held-item presentation,
healing effects, health display, grapple creation/status/position/release and
other item spawns retain that oracle's supplied boundaries. Every saved field,
guarded actor/model/control buffer, inventory byte, call sequence and returning
ABI agrees.

The 2,564 owned cases cover short healing wrap and signed clamps, poison-clear
order, signed duration/frame boundaries, held-item priority, camera word width,
unchecked refund indices and byte wrap, callback-side item/state mutation,
one-sided aim limits and distinct NPC direction paths. They check preserved
vector padding, explicit fire-arrow pad clearing, RNG-before-difficulty order,
grapple status width and early returns, position pad/height-quarter behavior,
wrapped abs and signed halving, failed motion selection, the rice mission
trigger and separate teleport recovery calls. Attachment retains the SDK's
square-root approximation: sqrt(1,000,000) returns 999 and produces pitch 511.
No private records, copyrighted assets or captured RAM are committed. These
instruction checks do not establish ordinary-play or complete-game equivalence.


## Swimming, diving, underwater kicks and breath restoration

`src/game.exe/actor_swimming.c` recovers `800265e4..800280cc` (6,888 bytes)
and the 224-byte table at `800125ac`. `RestoreActorBreath` in `item_medicine.c`
recovers `80055a7c..80055a8c` (16 bytes), setting the actor's breath byte to 100
and returning zero. Text, table, 80-byte controller frame and saved registers
match the default GCC 2.8.1 profile without padding or exceptional flags.

T1 `src/main.exe/MOTION.C::ActSWIM` and `turn_swimmer` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supply comparison context and the
cached full-width yaw pattern. T2 substantially expands water controls; its
shoreline tests, underwater steering, kick history, grapple and breathing actions
are established by JP instruction review and the existing
`jp-controllers/c/800265e4.c` export. PC
`crates/tenchu-core/src/tenchu2/control/swimming.rs` and private
`swimming-oracle.py` at `bd6b8e32db94d29823d7cd8dcd50df8ba41f4c9e` corroborate the
scalar behavior. No PC architecture or generated decompiler text is imported.
Names are descriptive recoveries, not T2 debug symbols.

`SwimProbeCorners` describes only the four pairs at `8008355c` used by this
controller. The identical pairs at `8008356c` have a separate caller, and the
terrain probe's corners at `800835dc` remain a separate binding. The shared
escape table uses a signed short mask without range checks. Border initialization
copies the existing SVECTOR including its pad; it does not assume an independent
zero mask. Block-scoped bank samples and grapple direction naturally reuse the
original local storage. Surface turning retains a signed full-width yaw and turn
before narrowing; underwater turning retains the independent direction checks.

`check_actor_swimming.py` reuses ThinkingMachine's saved-register checks,
HeightMachine's bounded GTE hook, ledge actor initialization, the hash-checked
motion-module loader and existing MCD loader. All 23,000 records from
`jp-swimming-oracle.jsonl` pass across 23 maps. Terrain queries, SDK movement,
RNG, breath medicine, motion selection and recovery execute in both images.
Root commitment/publication, posed-point and dimensions replies, equipment,
attack/jump requests, splash/voice/sound, held-item presentation, healing effects
and grapple creation/status retain the prior oracle's supplied boundaries.
Every saved field, guarded actor/model/control buffer, terrain/camera state,
ordered call and returning ABI agrees.

The 4,686 owned checks cover border-query order and callback reloads, accumulated
surface/dive masks, signed and out-of-range escape indices, short displacement
wrap, two-bank precedence, signed duration thresholds, first-frame/loop priority,
all seven-entry kick-history patterns, negative-loop wrap and opposing inputs.
They verify pitch-limit overshoot/order, full camera/status width, one-sided aim
limits, copied vector pads, grapple early returns, failed leap selection, model
height division, quantity underflow, breath restoration and duplicate state/common
splash calls. Table edits used by isolated fixtures are restored before each case.
No private records, copyrighted assets or captured RAM are committed. These
instruction checks do not establish ordinary-play or complete-game equivalence.


## Attack control, paired stealth updates and horizontal distance

`nonmatching/game.exe/actor_attack.c` recovers the complete behavior of
`8002a450..8002ba28` from JP instructions, using the private
`jp-controllers/c/8002a450.c` export as an analysis seed. It compiles to 5,584
bytes versus the original 5,592, with a 96-byte versus 88-byte frame. The original
92-byte dispatch table is at `8001270c`; draft table destinations differ with
code layout. This source remains outside matching coverage. The collision loop's
hoisted disable-mask register and spilled entry weapon pointer are the current
code-generation boundary, along with the folded initial stealth-action range
comparison. Default compiler flags are unchanged.

T1 `src/main.exe/MOTION.C::ActATTACK` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies algorithm comparison context.
T2's table-driven parts, combo sequences, ranged attacks and stealth completion
are verified against JP instructions rather than transferred by name. Read-only
PC references are `crates/tenchu-core/src/tenchu2/control/{attack,sequence,stealth}.rs`
and `crates/tenchu-assets/src/tenchu2/weapons.rs`, confirmed clean at revision
`e5c0ee4db9845ec6fea26a69d5e5a2fc3562b4bd`. The private `attack-oracle.py`,
`sequence-oracle.py` and `stealth-oracle.py` scripts under
`private/tenchu2-campaign-20261108` establish the saved-record boundaries. No PC
state architecture, generated decompiler text, game data or private records are
imported into source control.

`src/game.exe/horizontal_distance.c` independently recovers the 132-byte function
at `8002f428`. Its two input vectors, X/Z-only difference, 32767 per-axis bound,
wrapped abs/multiplication and original SDK square root are established directly
by the JP instructions and attack caller. It matches with the default profile.
The named AttackDefinition fields retain the original 16-byte layout. New names
for the attack controller, distance, water ripple, screen blend, kunai, arrow and
gun calls are descriptive recoveries, not T2 debug symbols; the effect/projectile
constructor bodies remain retail.

`tools/check_actor_attack.py` uses the existing ThinkingMachine ABI checks,
actor initialization, hash-checked data-module relocation, saved JP motion tracks
and bounded SDK square-root model. The draft is linked into its own RAM reservation
with its own switch table. All 29,400 attack, 30,744 sequence and 12,600 stealth
update records pass. The attack replay retains the old internal sequence bypass
and next-action supply; the sequence replay retains the pre-completion boundary.
The real epilogue is used after that boundary to check stack/saved-register
restoration. These two record sets do not imply an uninterrupted full-controller
playback. Paired-stealth records run through return with their original root,
grip, contact and screen-effect boundaries.

The fixture executes actual motion selection, movement, collision iteration,
contact updates, status, recovery and RNG where the corresponding oracle does.
Root publication, model-point replies, trail/effect allocation, voices, rumble,
projectile spawning and the other supplied boundaries are explicit. Spark-owner
observation preserves the original oracle's reviewed S0 collision-pointer
observation and validates its pool extent/alignment. Complete guarded actor,
model, spline, collision and target buffers, ordered call/math/RNG traces and
saved record fields agree between retail and the draft.

The 1,309 owned controller cases add combo-window/direction priority, projectile
frame gates, map/kind/RNG fire-arrow gates, kunai callback reloads, wrapped
attack-table indices, signed loop wrap, exact collision-flag equality, wrapped midpoint
arithmetic, callbacks changing positions/owners, contact endpoint precedence,
trail-mask shift wrapping and unchecked fifth-slot writes. They also exercise
entry-cached weapon identity, poisoned-entry full-width replies, always-updated
eligible steering, stealth abort/completion priority, failed selection, vector
pads and signed duration boundaries. Eighteen matching-distance cases include
wrapped input subtraction, INT_MIN, saturation edges and the original SDK's
quantization. None of these instruction fixtures establishes ordinary play or
complete-game equivalence.


## Hurt playback and downed/death handoff

`nonmatching/game.exe/actor_hurt.c` recovers `8002ba28..8002c394` directly from the
hash-checked JP GAME.EXE instructions. The private
`jp-controllers/c/8002ba28.c` export seeds the control-flow review; actual argument
widths, callback reloads, signed comparisons and return boundaries are checked in
the retail assembly. The 38-entry table occupies 152 bytes at `8001276c`. Default
compilation yields the exact 2,412-byte size and table, with two independent
comparison shifts reversed at `8002c130/8002c134`; the unit is not in matching
coverage. `ControlCurrentActorHurt` and its death-callee binding at `8002c394` are
descriptive names, not recovered debug symbols.

T1 `src/main.exe/MOTION.C::ActDAMAGE` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies comparison context, including
the same unclamped four-unit X/Z recoil pattern. T2's water/status branches,
knockback duration scaling, landing selection, health-based wait and death
handoff differ and are recovered from T2. The read-only PC reference is
`crates/tenchu-core/src/tenchu2/control/hurt.rs`, confirmed clean at revision
`3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538`. No PC state architecture is imported.

`tools/check_actor_hurt.py` preserves the boundaries documented by the private
`hurt-oracle.py` in `private/tenchu2-campaign-20261108`. It reuses the existing
ThinkingMachine ABI checks, actor/model initialization and verified JP motion
module/library loader. All 50,800 `jp-hurt-oracle.jsonl` records pass across
127 kinds through full controller return. Motion changes, recovery, movement,
SDK trigonometry and RNG execute directly. Root commitment, spline updates,
posed-point replies, presentation, equipment, alerts, floor alignment and death
remain supplied boundaries. The historical `bubbles` event name is retained for
its particle-mode-2 call to the existing `SpawnActorStepDust` binding at `8003db48`;
it does not substitute the different actor-healing effect at `8003f2c4`.

The 3,215 owned cases add recoil/turn arithmetic edges, short timer wrap,
first-frame priority, signed health extremes and kind wait bypasses, strict
landing/wait thresholds, requested-action precedence, signed duration shifts,
map/frame/RNG effect gates, coordinate overflow, double held-item hiding and
callback changes to playing action, flags, yaw, material, frame and RNG state.
They verify state 11 and loop 1 before the supplied death callback. Ordered calls
and RNG events, all saved fields, complete guarded actor/model/control storage,
and returning ABI agree. These are isolated instruction fixtures, not ordinary
play or proof of the unrecovered death controller. Game bytes, motion records,
decompiler exports and captures remain outside source control.


## Death playback, corpse carrying and blood-pool placement

`src/game.exe/actor_death.c` recovers the full 4,032-byte controller at
`8002c394..8002d354`, with 92 bytes of switch tables at `80012804`. Text, tables
and the 64-byte stack frame match under the default compiler profile. The private
`jp-controllers/c/8002c394.c` export is a control-flow seed; the full hash-checked
JP instruction listing establishes argument widths, signed comparisons, caller
state, cached model identity and callback reloads. No padding, register pinning,
assembly patch or exceptional flags are used.

T1 `src/main.exe/MOTION.C::ActDEAD` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` is an algorithm comparison reference; its
different action/state layout is not transferred. The read-only PC reference is
`crates/tenchu-core/src/tenchu2/control/death.rs`, confirmed clean at revision
`3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538`. The controller's descriptive name
does not assert a T2 debug-symbol identity. `CorpseProbeCorners` at `8008356c`
is a distinct table from the swimming corners at `8008355c`, despite equal data.

The 92-byte `SpawnCorpseBloodPool` wrapper at `8004192c` is independently recovered
from its complete JP listing and death caller. It queries model part 1, copies
all sixteen VECTOR bytes, subtracts 1024 from Y with retail wrapping, then calls
the still-unrecovered pool constructor at `80041988`. Both effect names describe
the reviewed call chain; they are not original symbols.

`tools/check_actor_death.py` reuses the existing ABI machine, actor initialization,
hash-checked JP motion module/library loader, map relocation and bounded SDK/GTE
model. Its 27,600 saved `jp-death-oracle.jsonl` cases across 23 maps retain the
boundaries in private `death-oracle.py`. Terrain, direction/movement, motion
selection and RNG execute directly. Posed points, voices/effects, floor alignment,
equipment, spline updates and collision/contact setup remain supplied. In
particular, the historical body-setup stub writes its original flags and sizes;
it does not establish the behavior of the actual body allocator. Private replay
also supplies the pool wrapper; owned wrapper cases execute the recovered code
and supply only the downstream constructor.

The 1,332 owned cases cover signed width/turn/pitch limits, carry movement versus
idling, strict angle and 500-unit height boundaries, failed pickup/drop selection,
negative yaw remainder, frozen corpse water/RNG gates, all shoreline masks,
full-width escape displacement, negative frame modulo and wrapped coordinates.
Cleanup cases check first-frame priority, truncating body resize and pool gates.
Stealth cases check abort/completion priority, the B14 height exception, single
event consumption, packed blood part/angle fields, sound/rumble ordering, temporary
player context and restoration, and callback changes to current parameters,
event pointers, model, dimensions and collision index. Guarded actor/model/control,
player, collision, point and event buffers, ordered calls/RNG/terrain queries and
returning ABI agree. These isolated fixtures do not establish ordinary play or
complete-game equivalence; private records and game bytes remain untracked.


## Actor water-effect dispatch and corrected effect names

`src/game.exe/actor_splash.c` recovers the complete 560-byte function at
`8002d63c..8002d86c` and its six-entry, 24-byte table at `80012864`. Both match
under the default compiler profile. The private `jp-controllers/c/8002d63c.c`
export seeds the review; the full JP instruction listing determines short mode
truncation, the floor/surface position snapshot, callback reloads, recursive
dispatch and null-velocity breathing call.

Read-only PC references are
`crates/tenchu-core/src/tenchu2/world/controls/effects.rs::splash` and
`crates/tenchu-core/src/tenchu2/effects/water.rs`, confirmed clean at revision
`3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538`. T1's water behavior in
`src/main.exe/MOTION.C` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`
provides comparison context, not a matching implementation. T2 silently returns
on unsupported short modes, whereas the PC reference reports an error; the C
recovery preserves T2.

Review of both effect constructors and the existing private `surface-oracle.py`
corrects an earlier naming inference: `8004518c` builds splash sprites, spray
particles and delayed ripples, so it is now `SpawnWaterSplash(position, size)`.
`80044f98` creates a single expanding ripple and is now
`SpawnWaterRipple(position, speed)`. The death source and attack/hurt drafts use
the corrected splash name at the same address. Their older fixture event label
`ripple` is retained for compatibility with saved records. This naming correction
does not claim either constructor's body as recovered C.

`tools/check_actor_splash.py` uses the existing instruction/ABI machine. Its
126 owned cases verify all six modes, floor selection only at water depth -1,
invalid modes and high-word argument truncation, actor/player and motion alert
gates, RNG ordering, recursive position resampling, model part 2 and full VECTOR
copy including its pad. Cases change position, current actor, player, motion,
water level and RNG seed across supplied callbacks. They check the original
uninitialized local pad with poisoned stack storage; the C does not invent a
zero write. RNG and recursive dispatch execute directly; effect constructors,
posed-point replies, voices and alert setup remain supplied. Guarded buffers,
ordered events and the returning ABI agree. Existing controller records stub
this helper, so these cases are its own isolated instruction evidence, not a
claim that those records exercise its internals or that ordinary play is proven.


## Terrain initialization and MCD relocation

`src/game.exe/terrain_init.c` recovers all 244 bytes at `8002d86c..8002d960`
with the unchanged default profile. The 280-byte frame contains the actual
256-byte pathname buffer. The full JP listing, stage caller at `80064d34`,
existing string bytes and private `jp-game/c/8002d86c.c` establish the behavior.
The decompiler export omits the map vararg from its printed sprintf call;
retail A3 and the caller prove that it is the signed short map argument.

`InitTerrain` clears TerrainAvoidWater before the 3,072-byte collision-pool
memset and ActorCollisionCount afterward. Negative short map arguments return
without replacing CurrentTerrain. Otherwise CurrentSequence 179/216 selects
`map2.mcd`, 245 selects `map3.mcd`, and all other values select `map.mcd`.
The original path formats and stage directory stay in their existing image spans.
The loader stores the file pointer and adds that base to each nonzero cell-node
offset, using the header's signed short cell count. It adds again on repeated
initialization of the same buffer; it does not validate offsets or mark relocation.

T1 `src/main.exe/CONFLICT.C::{InitConflict,LoadAreaMap}` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies comparison context, but its
collision reset and map format differ. Read-only PC references
`crates/tenchu-assets/src/tenchu2/{level,collision}.rs`, confirmed clean at
`3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538`, corroborate variant selection and
the MCD layout. Their safe asset-parser bounds are not inserted into retail C.

`tools/check_terrain_init.py` reuses the existing instruction/ABI machine and
volume reader. Real SDK memset/sprintf and the relocation loop execute; file
acquisition alone is supplied. All 131 owned cases and all 26 available MCD
files (2,173 cells) from the user's JP volume pass. Checks cover short argument
truncation, variant boundaries, signed count extremes through 32,767, null and
wrapped offsets, repeated relocation, callback changes and reset ordering.
Complete guarded map/pool buffers, untouched cursor/options/index fields, paths
and returning ABI agree. These are initialization fixtures, not disc-transport
or ordinary-play validation; no map data is committed.


## Horizontal distance with relative direction (2026-11-15)

`src/game.exe/distance_direction.c` reconstructs JP `8002f50c..8002f5c4`
(184 bytes) directly from the hash-checked original instructions. It uses the
existing verified GetDirection and SDK SquareRoot0 bindings. The descriptive
name is inferred from the arguments, output store and arithmetic, not a debug
symbol. No direct caller has been identified in the current GAME.EXE scan.

T1 `src/main.exe/HUMAN.C::GetTargetDistance` at reference revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed for algorithm context;
its actor-specific interface and direction arithmetic are not copied. PC
`crates/tenchu-core/src/tenchu2.rs::horizontal_distance` at
`3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538` corroborates the signed wrapped-abs
threshold and low-word square arithmetic. This helper takes end-minus-start
deltas because the same values also determine direction.

`tools/check_geometry.py` extends the existing PC math-oracle-derived bounded
Unicorn/GTE fixture, executing actual direction, ratan2 and square-root code.
It checks 900 returning cases and 24 cases stopped at the original SDK BREAK 7
addresses `80070be0` / `80070c68`. The latter expose ratan2's INT_MIN/zero-axis
division path before the direction store. Returning cases verify whole guarded
vectors/output, aliasing, sqrt inputs, stack/GP and preserved registers. No new
input replay framework, captured states or ordinary-play claim is introduced.


## Shared effect-pool ownership (2026-11-15)

`src/game.exe/effect_pool.c` independently recovers JP `8003b264..8003b3dc`
(88/152/60/76 bytes) using default compiler flags. Original allocation at
`8003a44c` requests 0x3e00 bytes, corroborating 64 records of 248 bytes. Reset
builds 64 pointers, while the allocator's unsigned cursor comparison stops at
slot 62. The header's first word is signed eviction priority; the second is the
handler index consumed by `8003b134` through table `80083734`. Names are
descriptive, not recovered symbols. `WeatherEnabled` / `WeatherAfterUpdate`
are corroborated by the rain/snow initializers `8004264c` / `80042ce0`, weather
controls `80042bfc..80042c28` and the gated callback dispatch in `8003b134`.
The post-update rain callback at `80042c28` drives flash/thunder behavior.

PC `crates/tenchu-core/src/tenchu2/effects.rs::{Effect::priority,Effects::insert}`
at `3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538` independently corroborates the
62-entry threshold and first priority-at-least-four replacement. Its Vec/error
architecture is not copied: JP uses a linked list and pointer stack, clears
reclaimed records twice through recursion, and has no null/eligible guard.
Existing private `sprite-oracle.py` / `surface-oracle.py` use the retail reset
and pool paths; `ribbon-oracle.py` instead supplies those boundaries.

T1 `src/main.exe/EFFECT.C::{DrawEffect,reset_effects_}` and `effect.h` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, viewer `src/effects.rs` at
`677cdc1f37710eec17b0479e7714dc3be09f2003`, and glitch-research
`tools/tenchu-sim/src/effects.rs` at
`05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511` were reviewed read-only. They describe
T1's 200-slot pool; that layout/architecture is not applicable to the JP T2 pool.

`tools/check_effect_pool.py` reuses the existing bounded instruction machine.
All pool routines, SDK memset and six empty-trail create/finish/remove cycles
execute directly. Owned fixtures verify every guarded pool/list/context byte,
ABI, allocation/clear call order, LIFO reuse, preserved stale links, signed
priority boundaries and duplicate insertion effects. Null-record reads are
explicit stopping boundaries for empty or fully protected exhausted lists; the
fixture does not fabricate successful recovery. No captured RAM, generated
code or new raw-input harness is committed, and these checks do not prove play.


## Point particles, water ripples and spray (2026-11-15)

`point_effect.c`, `ripple_create.c`, `water_ripple.c` and `water_spray.c`
independently recover JP `8003cb84..8003cbc4`, `800447e8..80044828` and
`80044f98..8004518c` (628 bytes total). Original instructions establish the
priority/handler pairs 4/1 and 12/13, 248-byte allocation, 12-byte payload offset,
complete VECTOR copy, signed speed/size operations and RNG sequencing. The
ripple allocator has reviewed callers in ripple and composite-splash spawning;
no direct GAME.EXE caller of the separate spray utility has been identified.

PC `crates/tenchu-core/src/tenchu2/effects/{water,points}.rs` at
`3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538` supplies behavior context. Private
`surface-oracle.py` / `sprite-oracle.py` field decoders and JP constructor/update
instructions corroborate PointEffect and SurfaceEffect payload offsets. Blood
positions use VECTOR.pad as a floor cache; standalone ripple/spray construction
copies that word from the input unchanged. SurfaceEffect's radial word is a
per-drop radius for blood and a speed for ripples. The C types describe the
original payloads; PC Vec/enum ownership is not copied.

T1 `src/main.exe/EFFECT.C::SetSplash` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed as an algorithm/name
comparison only. It creates a sprite splash in the different T1 effect pool,
not these T2 surface rings or four twelve-point spray bursts. The names remain
descriptive rather than assumed T1 symbol transfers.

`tools/check_water_effects.py` reuses check_effect_pool's complete guarded
memory fixture and the existing instruction/RNG machine. All allocations,
registration, eviction, SDK clears and 240 per-spray random draws run directly.
There are 263 owned cases, including aliased source buffers, full pools and
signed extrema, plus 132 pure-ripple records read from the existing private
JP surface oracle. The latter compare saved construction descriptors and seed
only; later update/render state and mixed-effect records are deliberately not
claimed. No game data or generated records are committed.


## Sprite allocation and composite water splash (2026-11-15)

`sprite_effect.c` and `water_splash.c` independently recover JP
`8003d6b8..8003d708` and `8004518c..8004547c` (832 bytes). Original instructions
establish the sprite constructor's pre-registration payload initialization,
the twelve-byte position and six-byte velocity fields, eight-particle/frame
arrays, the four spray/ripple pairs, signed size shifts and 240-call RNG order.
`80043154` initializes the 36-byte splash sprite descriptor at `800c5570`;
`8003d708` dispatches the payload motion callback, and `8003e7c8` corroborates
the ember callback's payload layout. Those dispatch/update routines are not
counted as recovered by this increment.

PC `crates/tenchu-core/src/tenchu2/effects/{water,sprites}.rs` at
`3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538` supplies splash/Embers behavior and
field context. Existing private JP Ghidra output was an analysis seed; original
instructions and byte-exact default-profile compilation are the evidence.
The T1 SetSplash comparison recorded above remains contextual: no T1 sprite
ownership or pool layout is imported. `include/water_effect.h` shares the
identical per-particle RNG arithmetic with the previously recovered water spray.

`tools/check_water_effects.py` extends its existing owned pool/RNG fixture to
480 cases and replays 284 existing JP surface-oracle construction records.
Original SDK trigonometry and the recovered GetMoveSpeed run directly. The
expected radial offsets use those separately checked SDK results, preserving
halfword narrowing and signed shifts; no trigonometric approximation is used.
Tests cover signed extrema, reused/aliased source records, ordered registration
snapshots, and single-eligible-slot exhaustion that erases a point burst before
the ripple reads it. The fixture checks a synthetic guarded sprite descriptor,
its pointer and the callback address; it neither imports sprite pixels nor
executes the ember renderer. Private before-update descriptors and final RNG
seed are compared, including mixed ripple/splash records. No private/generated
records, runtime assets or new input framework are committed.


## Point/rectangle updates and effect transforms (2026-11-15)

`point_draw.c`, `rectangle_create.c`, `rectangle_draw.c` and `effect_transform.c`
independently recover JP `8003ce44..8003d190` and `8003d344..8003d6b8` (1,728
bytes across five functions). Original instructions establish 48-halfword
integration including padding, the two gravity/submission orders, signed depth
and screen gates, old-age lifetime comparison, rectangle dimensions and the
88-byte ModelPart used for local-screen transform setup. Names are descriptive;
no T2 debug-symbol identity is asserted. TILE and RotTransPers3 declarations use
the PsyQ ABI corroborated by the existing T1 headers and the JP call sites.

PC `crates/tenchu-core/src/tenchu2/effects/points.rs::{Points::update,Drawing}`
at `3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538` supplies behavior context. Its owned
position/projection structures are not copied. In particular, the JP memory
loop integrates vector padding, and its point/rectangle implementations place
gravity on different sides of packet submission. T1 EFFECT.C's snow and generic
coordinate-based sprite paths at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` were
reviewed as transform/lifetime context; they use a different particle pool and
are not source matches for these T2 handlers.

`tools/check_point_effects.py` extends the existing bounded instruction/pool
fixtures and reads existing private JP surface/sprite JSONL records. Owned cases
cover three rectangle allocations, 48 transforms and 240 updates, checking
whole guarded state, ABI and payload snapshots at rendering boundaries. Actual
pool removal, SDK clears/clamps and matrix rotation execute; GsGetLs,
GsSetLsMatrix, RotTransPers3 and final tile submission receive controlled fixture
results or capture arguments. Matrix rotation expectations reuse the separately
checked SDK routine, not an approximate trigonometric model.

The optional replay verifies point-only state evolution from 1,153 saved records
(4,395 initial descriptors / 70,425 updates): 4,033 surface-oracle point bursts
and 362 sprite-oracle rectangle bursts. It does not replay other effect types
or claim mixed-scene ownership/rendering. The sprite oracle directs all points
to `8003d344`; its 327 unsized descriptors are excluded rather than attributed
to `8003ce44`. Parent identities are represented by owned fixture pointers and
checked for retention, without evaluating parent scene transforms. No private
records, generated data, assets or new input replay framework are committed.


## Weighted and directed particle setup (2026-11-15)

`point_burst.c`, `rectangle_burst.c` and shared `particle_burst.h` independently
recover JP `8003cbc4..8003ce44` and `8003d190..8003d344` (1,076 bytes). Original
instructions establish four weighted controls per velocity, twelve particles,
low-word multiply/add, signed right shift, halfword narrowing, variable left
shift and final gravity store. The directed helper's signed short spread forms
four controls from direction X/Z before calling the point initializer. Reviewed
point-initializer callers include `80041c40`, `80041e10`, `80041f08`, `8004209c`
and `800422fc`; `80045624` calls the directed wrapper. No direct GAME.EXE caller
of the separate rectangle initializer has been identified in the current scan.

PC `crates/tenchu-core/src/tenchu2/effects/points.rs::Points::burst` and
`crates/tenchu-assets/src/tenchu2/effects.rs::Rules::load` at
`3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538` corroborate the weighted arithmetic
and JP point-table locations. Private JP Ghidra output for `8003cd78` supplies
an analysis seed for its four local control vectors. Verification is against
original instructions and default-profile byte-exact compilation. The T2 table
addresses are explicit externs: point weights/shifts at `80083770` / `80083830`,
rectangle weights/shifts at `80083860` / `80083920`. No table values or T1 pool
architecture are copied into the repository.

`tools/check_particle_bursts.py` reuses the existing guarded instruction/pool
fixture. Its 312 owned cases compare full state and ABI with original tables
loaded from the user's image and synthetic coefficient/shift extremes. Aliased
inputs verify the origin-copy and per-component load/store order; wrapper cases
verify control snapshots and ignored direction Y/pad. No rendering boundary is
needed for these scalar routines, and no ordinary-play or whole-game inference
is made. Private/generated records and game assets remain outside Git.


## Sprite dispatch, linear motion and embers (2026-11-15)

`src/game.exe/{sprite_draw,sprite_embers}.c` independently recover JP
`8003d708..8003db48` and `8003e7c8..8003eb88` (2,048 bytes). Original instructions
establish callback dispatch, lifetime/age conventions, frame timing, shared
GsSPRITE mutation, projection/depth-bias ordering, scale narrowing, signed
rotation remainder, vertical integration and final linked-list removal.
The callback accepts opaque payload and obtains a typed SpriteEffect view; no
original T2 debug signature is claimed. Both units use default compiler flags.

PC `crates/tenchu-core/src/tenchu2/effects/sprites.rs::{Sprites::advance,Motion}`
at `3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538` provides linear/ember algorithm
context. Original T2 loads/stores resolve an earlier naming error: the halfword
at `0xce` accelerates linear vertical velocity; the halfword at `0xd0` supplies
rotation in both routines. The C fields are corrected to gravity/spin and the
water-splash initializer keeps its exact original stores. Private JP JSONL
records retain their older, reversed spin/gravity labels; conversion is explicit
in the replay encoder/decoder. All saved linear descriptors use zero in both
fields, so they alone could not expose that error. Owned nonzero cases verify it.

T1 `src/main.exe/EFFECT.C::{DrawSnow,draw_sprite_coord_}` and the earlier generic
sprite paths at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` remain transform/
lifetime comparisons only; their pool, payload, projection and clipping rules
are not imported as T2 behavior. The existing T1/PsyQ declarations and recovered
T2 model routines provide the coordinate/sprite ABI.

`tools/check_sprite_effects.py` reuses the existing instruction/pool machine and
saved JP sprite/surface JSONL files. It checks 492 returning cases and nine
stops at identified BREAK 7 sites, preserving partial state at invalid lifetime,
scale denominator and frame-count boundaries. Real removal, memset, clamp and
SDK matrix rotation execute; projection and final submission are supplied
boundaries. A synthetic callback verifies that the dispatcher rereads expiry
state after custom motion. Original/rebuilt whole guarded memory, preserved ABI,
per-call payload/coordinate/image snapshots and submission data are compared.

Optional replay covers 806 records with 5,388 linear/ember descriptors and
40,651 updates. It checks all 15,689 submissions in 203 records containing only
covered sprite motions; mixed records contribute only selected descriptor state.
Parent identities use owned pointer placeholders and are checked for retention,
without composing parent scene matrices. No captured RAM, sprite pixels,
generated/private records or new raw-input framework are committed. These checks
do not establish full projection, GPU rendering, ordinary play or whole-game
completion.


## Smoke and dust sprite motion (2026-11-15)

`src/game.exe/{sprite_smoke,sprite_dust}.c` recover JP `8003e260..8003e7c8`
(1,384 bytes), verified directly against original loads/stores, callers and
normal-profile byte-exact compilation. PC `effects/sprites.rs::Sprites::advance`
at the previously recorded `3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538` supplies
Motion::Smoke/Dust algorithm context. T1 EFFECT.C remains a broad transform/
sprite comparison only; its payload and emitter architecture are not copied.

The Japanese instructions establish the distinctions independently: dust always
loads frames[0], treats the duration array as per-particle sizes, ignores the
depth offset and does not write rotation. The current PC reference writes zero
rotation for dust; saved records start those descriptors at zero, so owned
nonzero images additionally verify retention. Smoke's frame/clock update precedes
DrawSprite, with the old selected image still submitted. Both callbacks preserve
signed age wrap and original exceptional division behavior. The named union in
SpriteEffect expresses the verified duration/size storage alias.

The existing `check_sprite_effects.py` fixture now covers linear, ember, smoke
and dust paths: 990 returning cases, 22 trap cases, 831 saved JP records with
5,608 descriptors / 42,590 updates and 244 complete supported-motion submission
records / 17,796 draws. Whole guarded pool/image state, callback/projection/draw
snapshots and ABI are checked. Dust tests include intentionally invalid unused
frame indices, nonzero rotation and bias; smoke tests include odd negative fades
and frame-count failure before submission. SDK memset/clamp/rotation and pool
removal execute; projection and final submission remain explicit boundaries.
Private records, generated output and game assets remain outside Git. No full
rendering, ordinary-play or whole-game completion is claimed.


## Healing, dispersing and sleep-gas sprite callbacks (2026-11-15)

`src/game.exe/{sprite_healing,sprite_dispersing,sprite_sleep_gas}.c` recover
`8003f7dc..8003fac0`, `800467d0..80046b94` and `80045800..80045a84`
(2,348 text bytes). Original JP instructions and default-profile exact compilation
establish each function. The healing and sleep-gas constructor callback stores
at `8003f3e8..8003f3f0` and `800457cc..800457d4`, existing JP sprite-oracle
motion map and PC `effects/{sprites,spawn}.rs` corroborate their descriptive names.
PC revision remains `3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538`; T1 EFFECT.C
continues to supply broad sprite/coordinate context, without importing its layout.

The original healing callback leaves rotation untouched, unlike the current PC
reference's zero assignment. Its two-phase RGB values wrap to bytes. Keeping a
named full integer intermediate reproduces the exact stores and avoids repeated
red-channel loads. Sleep gas clamps raw color and raw-minus-eight separately,
and retains image rotation and animation state. Dispersing smoke uses one fade
slope for three distinct base colors, expands XYZ, advances frames before draw
and integrates the emitter origin without gravity. All source-derived narrowing,
operation order, old-age gating and invalid-division traps are retained.

`tools/check_sprite_effects.py` extends the same pool/Unicorn fixture to seven
modes, with 1,737 returning cases and 42 trap cases. Existing private
`jp-{surface,sprite,sleep-gas,powder-particles}-oracle.jsonl` records contribute
2,052 sprite-bearing cases, 21,388 descriptors and 174,540 updates; 1,721 records
also compare all 283,392 sprite submissions. The sleep-gas cohort substitutes
sleep gas for dispersing smoke in its saved scenarios; powder adds another
constructor cohort. No claim of independently captured ordinary-play inputs is
made. Shared image state is retained across mixed supported motions. Actual
pool removal, SDK memset/clamp/rotation and recovered callbacks execute; projection
and final sprite submission are explicit boundaries. Assets/private records and
generated output are not committed, and whole-game recovery remains incomplete.


## Combat sparks and burning-actor construction (2026-11-15)

`src/game.exe/{hit_sparks,actor_burn,flame_spawn}.c` recover JP
`8003eb88..8003ec74`, `8003f580..8003f714` and `8003f714..8003f7dc`
(840 text bytes). Original instructions and exact compilation verify argument
widths, copied position extent, initialization order, packed burn parameters,
bone filtering, parent coordinate calculation and sprite image addresses.
Existing recovered actor-damage callers corroborate SpawnHitSparks and
SpawnActorBurn names. SpawnFlame is a descriptive name for the separate static
position constructor; no original symbol or currently active caller is claimed.

The fourteen bone indices at `80012a08` are directly recovered algorithm data,
emitted by the local C array initializer and verified separately as fourteen
rodata bytes. The build/matcher now accept non-word-multiple data lengths while
keeping aligned starts and all overlap/bounds/text checks. The original two-byte
padding following the array stays outside C coverage. Image descriptors at
`800c5138` (four frames), `800c5268` and `800c5610` are named externs; no pixels,
palette data or captured descriptors are copied into source.

PC `effects/spawn.rs::{Effects::burn,Effects::flash}` and the existing private
`sprite-oracle.py` at the previously recorded PC revision supply behavior and
serialization context. The original constructor retains unrecognized impact
values with a null image, and rereads the model's signed part count each loop.
The paired burn delay uses the full source-table index, without compacting skipped
bones. Whole-image matching verifies the rodata and all new text together.

`tools/check_sprite_spawns.py` reuses WaterMachine/pool construction and the sprite
decoder with explicit JP image identifiers. Its 615 owned cases cover constructor
state/ABI, source overlap, missing bones, integer/halfword edges, full pools and
single-slot reuse. An owned model-count alias in an allocated record verifies
post-allocation count reload. The existing three sprite/sleep-gas/powder cohorts
contribute 156 supported construction records / 176 calls / 1,082 descriptors;
mixed unsupported constructor sequences are excluded. Registration snapshots,
guarded model/input/image/pool/global state and RNG preservation are checked.
These checks execute actual pool code without presentation stubs but do not
execute drawing or establish ordinary play. Private records and generated output
remain outside Git.


## Dust, smoke and sleep-gas construction (2026-11-15)

`src/game.exe/{smoke_spawn,dispersing_spawn,sleep_gas_spawn}.c` recover JP
`8003ddec..8003e260`, `80046630..800467d0` and `80045694..80045800`
(1,920 text bytes). Original instructions, callers and whole-image matching
establish each branch, argument width, initialization sequence, helper call and
RNG consumption. Descriptive names replace the narrower earlier SpawnLandingDust
label; no original T2 symbols are claimed. Dust/large/small/puff image descriptors
at `800c5598`, `800c53c0`, `800c5448` and `800c50ec` are externs, with no asset
content copied into source.

PC `crates/tenchu-core/src/tenchu2/effects/spawn.rs::{Effects::smoke,
Effects::dispersing_smoke,Effects::sleep_gas}`, the existing private sprite/sleep-
gas/powder instruction records and JP function export supply behavior context at
the previously recorded PC revision. The retail sleep-gas argument is full-word,
with two shifted terms before signed-halfword angle narrowing; the PC API's i16
phase is not imported. T1 `src/main.exe/EFFECT.C::SetSmoke` was compared read-only
at the recorded T1 revision: its pool, spread, RNG and lifetime differ, so no T1
constructor implementation was imported.

`tools/check_sprite_spawns.py` extends the existing construction/pool fixture to
all three routines. The extra 567 owned cases bring its total to 1,182; RNG
entry seeds, movement calls, registration snapshots, memory guards, ABI and final
state are checked. Single-puff dispersal still consumes all 24 draws. Aliased
position/velocity input verifies allocation/copy/read ordering. Actual RNG,
movement and pool routines execute. Existing private cohorts now supply 398
supported records / 560 calls / 1,770 descriptors, with saved initial sprite
state and final seeds compared. No new raw-input framework or ordinary-play
claim is introduced, and private inputs/generated outputs remain outside Git.


## Movement trails and complete healing construction (2026-11-15)

`src/game.exe/{movement_trail,actor_healing}.c` recover JP
`8003db48..8003ddec` and `8003f2c4..8003f580` (1,376 text bytes).
Original instructions and exact compilation establish full-word kinds, signed
velocity operations, null-velocity bubble behavior, bone filtering, sprite and
rectangle setup, parent offsets and RNG order. The descriptive SpawnMovementTrail
name replaces SpawnActorStepDust to cover all three paths. Healing's six-byte
local initializer at `8008e928` is source algorithm data emitted as exact sdata;
image descriptors at `800c5498` and `800c55e8` remain external game data.

PC `crates/tenchu-core/src/tenchu2/effects/spawn.rs::{Effects::trail,Effects::heal}`,
`crates/tenchu-assets/src/tenchu2/effects.rs::Rules` and the already recorded
private sprite/sleep-gas/powder oracles provide behavior and serialization context
at the recorded PC revision. Retail handling of full-word negative/large kinds,
post-allocation signed model-count reads and trailing rectangle allocation are
verified directly; the narrower PC public arguments are not imported. No T1
function identity or source reuse is claimed for these T2-specific constructors.

`tools/check_sprite_spawns.py` reuses its existing real-pool/RNG machinery and the
water fixture's point decoder. New checks bring owned cases to 2,423 and saved
JP construction replay to 776 records / 1,375 calls / 4,516 descriptors. They
include velocity/input aliasing, null unused arguments, full pools, invalid bone
counts, high-bit palette modes, exact RNG entry seeds and a model count erased
by allocation. Actual constructors/helpers execute and guards, registrations,
ABI and saved results are compared; this is instruction-level evidence, not
ordinary play. Private inputs and generated outputs remain outside Git.


## Explosion groups and weighted fuse sparks (2026-11-15)

`src/game.exe/{explosion_spawn,fuse_spawn}.c` recover JP
`8003ec74..8003f138` and `80041f58..80042104` (1,648 text bytes).
Original instructions and exact compilation establish the five contiguous image
descriptors, frame durations, all flame/smoke/ember setup, mode-dependent random
ranges, final sound dispatch, and the fuse constructor's four samples before
allocation. The original single-iteration fuse group loop and delayed age
expression are preserved. The image bank at `800c5038` and ember image at
`800c5470` are externs, with no asset content copied into source.

PC `crates/tenchu-core/src/tenchu2/effects/spawn.rs::{Effects::explosion,
Effects::fuse}` and the existing private sprite/sleep-gas/powder instruction
records supply algorithm/serialization context at the recorded PC revision.
Retail full-word kinds and audio dispatch are recovered directly; only kind 2
suppresses sound, while any nonzero kind selects the smaller effect. The fuse
uses the already recovered InitPointBurst and its disc-sourced algorithm tables.
No T1 implementation is imported or original symbol identity asserted.

`tools/check_sprite_spawns.py` reuses the existing weighted-particle oracle and
real pool/RNG/movement helpers. Its extra 390 owned checks cover 96-versus-30
explosion draws, four pre-allocation fuse draws, full pools, single-slot reuse,
position overlap with allocated records and RNG state, height wrapping, frame
setup and sound-call ordering. The audio call is explicitly observed and stubbed;
no new audio implementation or ordinary-play evidence is claimed. The full suite
now has 2,813 owned cases and 1,589 supported saved JP construction records /
6,961 calls / 18,232 descriptors. Saved initial state, guarded inputs and algorithm
tables, ABI and final seeds match; private records and generated outputs remain
outside Git.


## Confusion powder and the actor flame fan (2026-11-15)

`src/game.exe/{powder_spawn,actor_flame_fan}.c` recover JP
`8004547c..80045694` and `8003f138..8003f2c4` (932 text bytes).
Original instructions and exact compilation establish the smoke and five directed
bursts, copied position extents/order, palette, no-RNG behavior, fixed part-eleven
origin, degree conversion, eight flame offsets and per-particle yaw reads.
The packed five-color initializer at `80012a18` is twenty bytes of source
algorithm constants, compiled and checked as rodata. Powder deliberately leaves
the local VECTOR's fourth word untouched before the existing initializer copies
it. No game asset content or generated decompiler output is committed.

PC `crates/tenchu-core/src/tenchu2/effects/spawn.rs::Effects::confusion_powder`,
`crates/tenchu-assets/src/tenchu2/effects.rs::Rules` and the existing private
`powder-particles-oracle.py` / `jp-powder-particles-oracle.jsonl` provide algorithm,
palette-location and serialization context at the recorded PC revision. The
flame fan is recovered directly from the JP instructions; its descriptive name
does not claim an active caller or a T1 function identity. No T1 implementation
is imported for either routine.

`tools/check_sprite_spawns.py` reuses the real pool and movement helpers and the
extracted directed-burst model in `check_particle_bursts.py`. New owned cases
verify stack padding, full/high-bit yaw, invalid part counts, allocation-overlap,
sequential yaw reads and single-slot eviction. The fan's model-world query is an
explicit observed boundary; supplied output can overlap the allocated record.
The directed/weighted model still passes its prior 312 cases, and the constructor
suite passes 3,227 owned cases. All 1,800 records in the three existing JP sprite/
sleep-gas/powder cohorts now pass construction replay (9,233 calls / 24,879
descriptors); no commands in those cohorts remain unsupported. Their saved
visible state excludes padding, which is checked separately with seeded stack
words. This is instruction-level evidence, with audio/world-point boundaries,
not ordinary-play validation. Private inputs and generated artifacts stay ignored.


## Sloped ripple update and projection (2026-11-15)

`src/game.exe/ripple_draw.c` recovers JP `80044828..80044f98` (1,904 text bytes).
Original instructions and exact compilation establish age/expiry ordering,
wrapped radius, the color's byte load, all four quadrant updates, repeated
signed divisions, culling and depth averaging. The unused 88-byte model-part
clear is observable and retained. The ripple image template at `800c5218` stays
external. `include/graphics.h`'s POLY_FT4 declaration follows the PsyQ ABI already
available in T1 `include/psxsdk/libgpu.h` at the recorded T1 revision, checked
against the JP projected XY and UV offsets and forty-byte copies.

PC `crates/tenchu-core/src/tenchu2/effects/{water,surface}.rs` and the private
`jp-controllers/c/80044828.c`, `surface-drawing-oracle.py`, `surface-oracle.py` and corresponding
JP JSONL records provide algorithm/serialization and prior analysis context at
the recorded PC revision. C control flow and SDK boundaries are recovered from
retail; the PC architecture and generated decompiler text are not imported.
No T1 ripple function identity or original T2 symbol name is asserted.

`tools/check_surface_effects.py` reuses the pool/point instruction machines,
transform-event model and signed division reference. It verifies 1,404 owned
returning cases, four first-quadrant division traps, 352 saved drawing records /
236 quads and 617 saved state records / 55,990 ripple updates. Transform/model
setup and pool removal execute; matrix composition, SDK projection and flat-quad
submission are explicit observed boundaries matching the private oracle's
scope. Checks include age/geometry/color overflow, signed culling, exact input
and template preservation, list state, call order and returning ABI. This is
instruction-oracle evidence, not GPU or ordinary-play validation. No private
records, image templates, generated outputs or game assets are committed.


## Blood-pool placement, growth and fading (2026-11-15)

`src/game.exe/blood_pool_{create,draw,spawn}.c` recover JP
`800414b0..8004192c` and `80041988..80041ae4` (1,496 text bytes). Original
instructions and exact compilation establish allocation priority/handler,
return type, full VECTOR copying, terrain sampling and repeated current-node
reads, wrapped plane extents, material-dependent age, growth and two-pass fade.
The image at `800c5010` and mask CLUT at `8008eb20` remain external; the latter
has a verified GP-relative halfword access. No asset values are copied into C.

PC `crates/tenchu-core/src/tenchu2/effects/blood.rs::{Pool::update,
Effects::death_pool}`, `surface.rs` and the previously cited private
surface-oracle sources/JSONL supply algorithm and serialization context at the
recorded PC revision. The private Ghidra export `jp-controllers/c/800414f0.c`
was consulted as analysis context; no generated decompiler output is imported.
The T2-specific source, culling and ABI are recovered directly, without a T1
function-identity claim or compiler exceptions.

The existing `tools/check_surface_effects.py` machinery now also covers 205
owned construction cases and 1,296 update cases, including pool exhaustion,
source/node aliasing, height-query side effects, signed growth and geometry,
flat-plane fallback, fade threshold and packet state. Terrain calls are explicit
supplied boundaries for construction. Pool lifecycle and model-transform setup
execute normally; SDK matrix composition, projection and quad submission are
observed/supplied boundaries. All 332 existing JP blood-pool drawing records /
327 quads and 325 state records / 38,917 updates pass, alongside prior ripple
coverage. State-record sets can overlap; counts are not unique totals. These
checks do not establish GPU rendering or ordinary play. Private records,
templates and generated outputs stay outside Git.


## Blood-drop motion, terrain contact and drawing (2026-11-15)

`src/game.exe/blood_{create,draw,airborne,submerged,wall,ground,water}.c` recover
JP `80040110..800414b0` (5,024 text bytes). Retail instructions, dispatcher
contact branches, template references and exact default-profile compilation
establish the seven descriptive function names, source arithmetic and ABI.
The four image templates and mask palette coordinates remain external.

Read-only PC revision `3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538`,
`crates/tenchu-core/src/tenchu2/effects/blood.rs::{Blood::update,Drop::billboard,
Drop::land}` and `surface.rs` supplied algorithm/field context. Private Ghidra
exports `jp-controllers/c/{80040150,8004028c,800406c4,8004090c,80040c38,
800410a0}.c` were consulted for analysis, alongside the original disassembly.
No generated output was imported and no T1 function identity is claimed.
Retail differs from the guarded PC terrain code: a failed second query can
dereference a null current node. The recovered C preserves that behavior,
the pre-clamp impact sound position and post-query node sampling. Plane
divisions, delayed/signed age behavior, partial state before traps, narrow
geometry and fade/growth order are likewise established from retail code.

`tools/check_blood_effects.py` extends the existing instruction-machine family
and disc-map loader. Its 1,425 returning owned cases and thirteen stopping-point
cases check dispatch, movement/contact, lifetime, geometry/submission inputs,
projection boundaries, division/null-node stops, list ownership, guards and ABI.
The private `surface-drawing-oracle.py` and `surface-oracle.py` JSONL formats
are reused: 316 blood drawing records / 228 quads and 548 blood-bearing state
records / 50,824 updates / 303 sound positions pass. The latter execute actual
terrain queries against the user's disc maps. Their saved final states/sounds
are independent evidence; original/rebuilt mutable-state agreement is checked
separately from predicted list state and immutable map/guard preservation.

SDK matrix composition/projection, final drawing and sound remain explicit
observed/supplied boundaries. Null-node reads stop at the same 0..15 range that
the old capture generator excludes; this does not model PS1 exception handling.
The checks establish neither GPU output nor ordinary play. Private captures,
disc data and generated results remain outside Git.


## Blood emission and impact-particle construction (2026-11-15)

`src/game.exe/{impact_particles,directional_blood,narrow_impact_particles,
hit_blood}.c` recover JP `80041ae4..80041f58` and `80042104..80042130`
(1,184 text bytes). Retail instructions and exact default-profile compilation
establish input narrowing, normalization versus direct-vector use, RNG/allocation
order, twelve-particle weighted bursts, packed-color storage and return types.
SpawnDirectionalBlood returns its payload despite the initial Ghidra void
prototype. The SDK VectorNormalS entry at `8006fddc` is now declared explicitly;
it is not counted as recovered SDK source.

The larger emitter `80042130..8004264c` is preserved separately as
`nonmatching/game.exe/blood_spawn.c`. Its 1,308-byte draft has the retail stack
size/control flow and nineteen differing register-allocation instruction words.
It is excluded from matching totals. Phase accesses at `8008e930` use verified
GP-relative full-word writes and unsigned-halfword reads. No binary data is
embedded, and no compiler exception or assembly barrier is used.

Read-only PC revision `3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538`,
`crates/tenchu-core/src/tenchu2/effects/blood.rs::{Effects::blood,
Effects::directional_blood}` and `spawn.rs::{Effects::impact,Effects::story_sparks}`
provide algorithm context. Private Ghidra exports
`jp-controllers/c/{80041ae4,80041c94,80042104,80042130}.c`, the original
instruction listings and existing `surface-oracle.py` provide supporting
analysis/serialization evidence. T1 `src/main.exe/EFFECT.C::SetBlood` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed read-only; its per-slot
randomized blood architecture differs, so it supplies no function-identity claim
or imported implementation for this batch.

`tools/check_blood_spawns.py` reuses the existing pool, weighted-burst and RNG
expectations, surface decoders and `HeightMachine.normal` bounded GTE hook.
The original SDK normalizer/trigonometric helpers execute as algorithm
dependencies, not independently recovered C. Original/rebuilt runs and the
separately linked emitter draft pass 437 returning owned cases and six explicit
first-remainder zero-speed stops. Guards, ABI, call order, allocation snapshots,
RNG, packed color/padding and input aliasing are checked. All 1,200 saved JP
surface-construction records / 2,270 calls / 7,475 descriptors replay, with
all five command kinds supported and actual disc-map terrain queries. Captured
descriptors, final RNG and phase are independent evidence; matching three-run
memory/call traces are checked separately. Neither drawing nor ordinary play
is established. Captures, disc maps and generated results remain outside Git.


## Blood-emitter matching completion (2026-11-15)

The emitter documented above is now `src/game.exe/blood_spawn.c`, with all
1,308 bytes exact under the default compiler profile. Reusing the first
point-burst counter for the final random drop-count bound reproduces retail
register allocation; no algorithm change, special flags or assembly was needed.
The same retail instructions, PC revision and private construction records
remain the provenance. The fixture now compares original/rebuilt images without
a separately linked draft. Its 437 returning cases, six zero-speed stops and
all 1,200 saved records / 2,270 calls / 7,475 descriptors pass. Matching coverage
now includes this function; ordinary-play and GPU claims remain unchanged.


## Weather initialization, respawning and thunder (2026-11-15)

`src/game.exe/{rain_init,rain_reset,weather_control,snow_init,snow_reset}.c`
recover ten functions / 1,416 bytes at `8004264c..800427d8`,
`80042afc..80042e18` and `8004303c..8004311c`. Retail instructions, weather
callback/data accesses and exact default-profile compilation establish the
descriptive names and ABI. The two drawing callbacks and patterned screen-blend
callee at `8003ba58` remain external; no recovery of those bodies is claimed.
Private Ghidra `jp-controllers/c/{8004264c,80042afc,8004303c}.c` supplied
supporting analysis. Generated code was not imported.

Read-only PC revision `3bd30b70ebdc8ed6ca2483aecdceb08f5b5d2538`,
`crates/tenchu-assets/src/tenchu2/campaign.rs::Campaign::parse` establishes the
sixteen-byte sequence record at `80084b2c`, including the event-kind gate.
Private `camera-oracle.py::state` corroborates eye/reference/roll fields at
`80094608`. The GsRVIEW2 declaration is adapted from read-only T1 revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, `include/psxsdk/libgs.h` and
checked against those T2 accesses. T1's per-slot snow implementation in
`src/main.exe/EFFECT.C` was reviewed; no shared weather-function identity is
claimed. No tables, templates or capture data are embedded in the new sources.

`tools/check_weather.py` extends the existing instruction/allocator/RNG/guard
helpers. It verifies actual allocation and exhaustion, explicit supplied null
allocation returns, partial initialization, callback retention, halfword timer
wrap, density division stops, real RNG ordering, terrain cursor handling and
per-particle camera reloads. 112 initialization/allocation cases, 195 returning
controls, 42 density traps, 10,317 thunder ticks and 112 respawns pass.
Terrain results, final patterned drawing and sound are explicit call boundaries.
There is no captured-weather or ordinary-play validation claim for this batch.


## Complete rain/snow update and drawing (2026-11-15)

`src/game.exe/{rain_draw,snow_draw}.c` recover `800427d8..80042afc` and
`80042e18..8004303c` (1,352 bytes). Retail instructions, the previously recovered
initializers/resetters, callback installation and exact default-profile builds
establish countdown, block-stride, geometry, culling, RNG and respawn behavior.
The source retains the nested rain splash-window checks and explicit low-half
velocity reads. There are no compiler exceptions, assembly barriers or data
imports. The LINE_G2 SDK layout is consistent with the project's existing PsyQ
packet declarations and retail accesses. Rain/snow templates and the Gouraud-line
submission body at `80043808` remain external.

`tools/check_weather_drawing.py` reuses existing instruction/model/particle/sprite
fixtures and the weather reset/RNG oracle. 858 returning ticks and two scaling
stops pass independent scalar state and call expectations, including persistent
block-lifetime sequences. The actual recovered movement, model updates,
transform setup, RNG and block resetters execute. SDK trigonometry remains an
algorithm dependency; matrix composition/projection, final submission and terrain
heights are explicit supplied/observed boundaries. These checks establish neither
GPU output nor ordinary play, and no saved weather capture is claimed.


## Effect primitive and texture-page submission (2026-11-15)

`src/game.exe/gpu_packets.c` recovers seven functions / 2,136 bytes at
`80043518..80043d70`. Retail instructions, existing particle/ripple/blood/weather
callers and the flat-quad call at `80061d88` establish descriptive identities,
argument order, packet sizes and memory effects. Exact compilation under the
default GCC 2.8.1 profile verifies every instruction. No original function-name
identity with T1 is claimed.

`include/gpu_packets.h` adapts PsyQ tag, texture-page and construction macros
from read-only T1 revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
`include/psxsdk/libgpu.h`. TILE_1, POLY_F4 and DR_TPAGE declarations follow the
same SDK packet layouts, checked against retail loads/stores and byte lengths.
The existing T1 EFFECT.C/PREVIEW.C usages were consulted for API context;
T2's wrappers were reconstructed from its own instructions. No image templates,
asset data or generated source were imported.

`tools/check_gpu_packets.py` reuses ThinkingMachine, model-draw SDK addresses
and effect-pool guard/patch helpers. It checks 756 primitive/alias cases,
845 texture-page coordinate cases and 54 consecutive submissions against
scalar memory/link expectations while executing both original SDK work-base
accessors. Inputs, padding, guards, short arguments, wrapped depth, overlapping
structure assignments, DMA chain order and ABI are covered. This is owned CPU
packet evidence, without captured GPU output or ordinary-play claims.


## Complete screen-effect packet generation (2026-11-15)

`src/game.exe/{screen_blend,screen_blend_prepare,screen_pattern_draw,screen_color,
screen_pattern}.c` recover five functions / 3,372 bytes at
`8003b3dc..8003c108`. Exact default-profile compilation, original callers and
retail instructions establish the descriptive identities, signed arguments,
tick/cache behavior, scratchpad layout and packet sequence. Private Ghidra
exports `jp-controllers/c/{8003b3dc,8003b89c,8003ba58,8003bf20}.c` at the
existing read-only PC analysis location were consulted; generated source was
not imported. The template initializer within `8003a44c` corroborates left,
right, upper and lower sprite names, dimensions and source UVs. Those templates
and the initializer body remain external in this increment.

The SPRT, POLY_G4 and DR_STP layouts and setXY4/setXYWH macros extend the PsyQ
header adaptation from T1 revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
`include/psxsdk/libgpu.h`. SDK MargePrim (`8006f460`) and SetDrawStp
(`8006f4a0`) are verified by their original instruction bodies and T2 call
sites, not by a T1 function-name match. They remain raw SDK code and are not
included in C recovery totals. All game code in this increment is independently
reconstructed; no asset or template bytes are embedded.

`tools/check_screen_effects.py` reuses PacketMachine, existing guard/state tools
and the recovered clamp, executing the real SDK packet/work helpers. Its
22 pattern initializers, 304 patterned overlays, 210 color overlays and
167 mask/framebuffer cases check independent scalar expectations, including
retained pattern data, two-stage saturation, packet/padding bytes, tick wrap,
depth offsets, SDK merge failures and ABI. No saved screen-effect capture,
GPU rendering or ordinary-play result is claimed.


## Mission effect selection and dispatch (2026-11-15)

`src/game.exe/{effect_reset,map_effect_init,map_effect_update,map_effect_clear,
effect_dispatch,texture_effect}.c` recover `8003ab40..8003b264` and
`8003c108..8003c1e8`: nine functions / 2,052 text bytes plus two switch tables
(132 bytes). Exact default-profile compilation, original call sites, dispatch
indices and the reviewed pool/weather/primitive APIs establish the identities.
Private PC analysis `jp-controllers/c/{8003ab60,8003ae78,8003c1e8,8003c418,
80046cfc,80046f34}.c` was consulted for types and dependencies; no decompiler
output was imported. The texture-animation and scroll payloads follow original
halfword/byte accesses; two scroll option bytes remain opaque. The leaf name is
corroborated by PC `crates/tenchu-core/src/tenchu2/effects/paper.rs` and
`docs/tenchu2-reuse.md`; the other wind-quad variant retains the descriptive
SpawnWindDebris name without claiming its texture identity. Both emitters and
the ambient ripple/impact bodies remain external in this increment.

The scratchpad macro reference and revision remain those documented above.
Its real stack switch/restoration is grouped into a single volatile asm
statement each, preserving the six hardware operations and existing clobbers.
The dispatcher uses two such pairs: 48 reviewed inline assembly bytes within
its 304-byte C unit. No new compiler barrier, register pinning or compiler
exception is used. Retail instructions verify the original stack restoration
before post-weather/map calls and the fifth flame template's UV writes.

`tools/check_map_effects.py` reuses PoolMachine, the SDK RNG oracle, guarded
state helpers and ABI checks. It checks construction, map/resource selection,
cleanup bugs, ambient RNG order and mutable-list/stack callback dispatch against
independent expectations. Original SDK RNG and recovered pool/clear operations
execute directly. Other named effects are observed call boundaries. There is
no new raw-input framework, captured mission evidence, GPU output or ordinary
play claim. The earlier terrain-probe fixture revalidates the shared stack macro
on its owned/synthetic cases; saved terrain records are not newly replayed here.


## Complete texture animation and water-scroll callbacks (2026-11-15)

`src/game.exe/{texture_animation,texture_scroll_init,texture_scroll}.c` recover
`8003c1e8..8003c848` (three functions / 1,632 bytes). Retail instructions and the
previously recovered constructors/mission layer setup establish the layouts,
byte timer transitions, split flags and signed remainder boundaries. Private
`jp-controllers/c/{8003c1e8,8003c320,8003c418}.c` exports were consulted as
analysis; the source is independently reconstructed and uses default flags.
The DR_MOVE layout and SetDrawMove declaration follow the same read-only T1
PsyQ header revision recorded above, verified against JP SDK `8006f400`.
That SDK body remains raw, outside C coverage.

`tools/check_texture_effects.py` extends the existing packet/guard, pool,
remainder and ABI helpers. It executes real SDK move-packet/work functions,
checking all emitted packet bytes and ordering links even for zero dimensions.
The optional `jp-water-scroll-oracle.json` replay follows the original
`water-scroll-oracle.py` experiment's six maps, two layers and 100 sequential
ticks, including the initializer-to-scroll callback transition. Recorded
rectangle fields and move submissions agree for all 1,200 records; recovered
pool construction and mission setup execute rather than supplying constructor
returns. The source oracle and its records are read in place from the existing
private PC analysis directory. They remain instruction evidence, not captured
GPU output or ordinary-play input/state replay. No data/assets were imported.


## Quad particles, wind and ambient emission (2026-11-15)

`src/game.exe/{quad_effect,quad_draw,wind_spawn,wind_update,ambient_effects}.c`
recover `80043d70..80043fe8` and `80046cfc..80047438`: seven functions /
2,484 bytes. Retail instructions, the effect dispatch table and existing map
callers establish the descriptive identities and QuadEffect layout. All match
under the unchanged default compiler profile. The existing PsyQ vector/quad
layouts and SDK declarations are reused; no new header or asset bytes are
imported. T1 EFFECT.C was reviewed for context, without claiming a shared T1
quad-function identity.

Read-only PC `crates/tenchu-core/src/tenchu2/effects/{paper,water}.rs` supplies
algorithm/naming context for leaves and ambient ripples. Private Ghidra exports
`jp-controllers/c/{80043dc0,80046cfc,80046f34,80047208,80047334}.c` were consulted
as analysis seeds. T2 instructions establish actual batch delay (-4 times the
requested count), nine RNG calls per particle, concentrated spread and variant
template addresses. WindDebrisQuad is deliberately descriptive; its texture
identity is not inferred from an address. No PC architecture or generated C is
copied. Existing PC/T1 revisions remain the ones recorded above.

`check_quad_effects.py` reuses the pool, particle/transform, RNG and ABI fixtures.
Actual allocation/removal, RNG, SDK rotation and recovered transform setup run;
projection/composition and submission remain boundaries. It also reads the
existing `jp-paper-oracle.jsonl` in place, following `paper-oracle.py`'s delayed
ages and update order from its saved initial states. The recovered dispatcher
and original paper motion bodies reproduce all 240 after-states over 28,038
calls. Paper motion/constructor C recovery and its saved construction/seed
comparisons remain outstanding; these records do not establish GPU or play.

`check_ambient_effects.py` reuses blood/impact/ripple construction expectations
and the existing HeightMachine normalization emulation. Real VectorNormal,
weighted-particle construction, SDK RNG and pool functions execute. Owned terrain
responses and deliberate camera/player mutations isolate the wrapper's sampling
order, material gate and lifetime override. This is bounded CPU evidence, not
saved ambient captures or ordinary-play validation. No private records or assets
are committed.


## Complete actor paper construction and motion (2026-11-15)

`src/game.exe/{paper_spawn,paper_motion}.c` recover `80043fe8..800447e8`:
five functions / 2,048 bytes. Descriptive names and the payload layout follow
retail instructions, the quad dispatcher and the read-only PC scalar algorithm
in `crates/tenchu-core/src/tenchu2/effects/paper.rs`, at the previously recorded
PC revision. Private `jp-controllers/c/80043fe8.c` and
`jp-charms/{800443e8,800444c0,800445f8,80044740}.c` were analysis seeds.
No generated decompiler output, PC architecture or game data was imported.

`tools/check_paper_effects.py` reuses QuadMachine and the existing pool, RNG,
ABI and SDK trig helpers. Owned expectations check allocation order, each random
sample, all payload bytes, guards, narrow arithmetic and phase changes. The
model-world-point boundary deliberately distinguishes the two selected parts.
Actual recovered movement and real SDK sine/cosine execute; the expectation
uses the same verified SDK tables with separate scalar multiplication/shifts.

The optional `jp-paper-oracle.jsonl` replay now follows the complete existing
`paper-oracle.py` sequence: original seed, commands/model-point returns, before
state, final seed, chosen boundary age and subsequent dispatcher ticks. Both
model parts return the command position to reproduce the saved experiment's
world-point hook. All 240 cases / 655 constructors / 28,038 dispatcher calls
agree, including pool reuse across five spawn commands. The quad fixture's
projection/composition/submission boundaries remain; these are saved instruction
records, not rendered pixels or ordinary-play input/state captures. Private
records remain outside Git and are read directly from the existing PC directory.


## Effect resource initialization and texture templates (2026-11-15)

`src/game.exe/effect_init.c` and `effect_texture.c` recover four functions /
2,744 bytes at `8003a44c` and `80043154..80043518`. Private
`jp-controllers/c/{8003a44c,80043154,8004324c,800433c4}.c` supplied analysis seeds;
retail instructions establish field widths, GP accesses, load order and aliases.
T1 `src/main.exe/{IMAGES,EFFECT,3DCTRL}.C` was reviewed read-only for sprite,
archive and UV context at the previously recorded revision. T2 uses different
initialization and UV rules; no shared function identity is claimed. `setUV4`
and `getClut` follow T1's PsyQ `include/psxsdk/libgpu.h`, verified against T2.
The SDK SetSprt/GetTPage/memset bodies remain raw dependencies.

The six-entry explosion declaration follows the initializer's common base and
0xb4 final-slot offset, which is also SmokePuffSprite. EffectSprite20 names an
archive slot without inventing a texture identity. ScreenOverlaySprite is
corroborated by `8004311c`'s color/scale/draw wrapper; SmallDigitSprite by
`800620dc`'s decimal-digit UV traversal. AlternateWeaponTrailQuad is descriptive
pending recovery of its complete caller. These are T2 names, not debug symbols.

`tools/check_effect_resources.py` reuses the graphics fixture's synthetic TIM
builder, expected palette changes, GPU/file boundaries, allocator/list checks,
ABI checker and guarded byte helpers. The real heap allocator/free, pointer-bundle
relocator, SDK TIM parser, recovered TIM loader, three texture initializers,
SDK sprite primitive initialization and effect reset execute. Expected template
bytes and ordered uploads are checked for both retail and rebuilt images. No
captured data, generated C, binary bytes or original assets are imported, and no
ordinary-play or rendered-pixel claim is made.


## Line trails, projected quads and actor shadows (2026-11-15)

`src/game.exe/{line_trail,projected_quad,actor_shadow}.c` recover
`8003fac0..80040110` (seven functions / 1,616 bytes). Retail instructions and the
dispatch table establish allocation priorities, payload field widths, packed
coordinates and callback behavior. Private Ghidra exports
`jp-controllers/c/{8003fafc,8003fcec,8003fdb8,8003fddc}.c` were consulted as
analysis seeds. The missing constructor/sampling exports were reconstructed
from direct disassembly. The projected-quad payload's unaccessed interior remains
opaque rather than assigning an unsupported structure meaning.

Read-only PC `crates/tenchu-core/src/tenchu2/effects/shadow.rs`, at the previously
recorded revision, corroborates the foot/floor maxima, squared-length comparison,
geometry and image entry 28. The actual T2 wrapper verifies actor offsets and
signed width; this establishes ActorShadowQuad at `800c5510` and supersedes its
provisional trail-template label. No PC architecture or generated C is imported.

`tools/check_effect_geometry.py` extends the existing pool/transform fixtures,
reusing `HeightMachine.normal` for SDK short-vector normalization. Expectations
independently construct colors, corners, coordinate writes and list transitions;
SDK normalization supplies its verified table arithmetic. Owned projection
responses exercise the caller's culling and depth calculations, including a
template mutation before its late copy. This is bounded CPU/ABI evidence, not
saved actor-shadow captures, rendered pixels or ordinary play.


## Model fragments and remaining sprite wrappers (2026-11-15)

`src/game.exe/{fragment_effect,fragment_draw,screen_overlay,story_sprite}.c`
recover five functions / 1,684 bytes at `80045a84`, `80045b30`, `80046250`,
`8004311c` and `80046b94`. Fragment drawing also recovers its 32-byte local
identity-matrix initializer at `80012a2c`. The complete initializer at `80045b98`
is retained separately in `nonmatching/game.exe/fragment_init.c`; its instruction
fixture agreement does not make it an exact source unit.

Retail instruction inspection and private analysis seeds
`jp-controllers/c/{80045a84,80045b30,80045b98,80046250,8004311c}.c` establish
layout, widths, operation/call order, lifetime, packet and UV behavior. The
story-sprite body was reconstructed from direct disassembly; read-only PC
`crates/tenchu-core/src/tenchu2/story/effects.rs::animate_sprites` corroborates
its caller and scaling/depth extension, reviewed at PC revision
`4c06c1c7d511db5034e68b6cf31ad4287f85fe2f`. ModelInstance/ModelFace reuse previously
verified T2 layouts. IdentityMatrix at `80083d24` is a separate raw data dependency.
No matching T1 fragment routine or existing private fragment capture was found;
no shared game-function identity is claimed.

T1 `include/psxsdk/{libgpu,libgte}.h` was reviewed read-only at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` for PsyQ packet/matrix ABI and macros.
The GT3 layout/setPolyGT3 macro follows that ABI and T2 accesses. New SDK bindings
are verified at their T2 call targets; their bodies remain raw dependencies.
Generated decompiler C, binary bytes and original assets are not imported.

`tools/check_fragment_effects.py` reuses the existing effect-pool, allocator,
RNG, packet-link, short normalization, spline COP2 and saved-register fixtures.
Its narrow COP2 extension handles SDK matrix-stack control transfers, fixed-point
cross product and saturated matrix multiplication. Independent scalar geometry,
packet and lifetime expectations check the retail image, exact rebuilt image,
and separately linked initializer draft. Normalization uses the verified SDK
instruction/table path. Camera composition and projected coordinates/depths are
supplied. Heap payload patterns expose the original unwritten UVs/vertices/pads;
full-system lifetime replay verifies final draw-before-free ordering. These are
owned CPU fixtures, not an ordinary-play replay or full GTE/GPU validation.

`tools/check_model_draw.py` reuses its existing projection/submission boundaries
for the sprite wrappers. Real coordinate initialization/SDK rotation and sprite
wrapper execute, with controlled mutations establishing limit reload and scale
restoration. Existing world/model checks remain in place.


## Streamed map-model helpers (2026-11-15)

`src/game.exe/{map_model_init,map_model_storage,map_texture_animation}.c`
recover five functions / 1,280 bytes at `80047544`, `80047630`, `80047e70`,
`80047f58` and `8004814c`. Private `jp-controllers/c` exports for those addresses,
plus `80047750` and `800482f4`, supplied analysis seeds and callers. Direct retail
instruction inspection verifies field widths, unconditional relocation, preserved
root translation, signed page traversal, fixed memory partitions and the texture/
CLUT copy sequence. No generated C or game data is imported.

The MapModelSlot layout embeds the previously verified ModelInstance and appends
two short page fields. Fixed map storage ends at `80141000`, the separately
verified heap base. Callers establish the 128-slot and 1,360-page capacities;
slot initialization and page-owner initialization are distinct from storage reset.
T1 `src/main.exe/WORLD.C` at the previously recorded revision was reviewed for
world/map-loading context, but T2's streamed page cache differs. No T1 function
identity or architecture is claimed. The existing T2 texture-effect layout and
allocator are reused without importing another implementation.

`tools/check_map_models.py` reuses model-coordinate, pool, heap-boundary, ABI and
texture-packet fixtures. Expectations independently construct relocated headers,
coordinate links, slot/page state and animation payloads. Its animation cycle
uses the existing texture-copy expectation and actual packet helpers. A controlled
allocation-time configuration mutation checks when the palette table is sampled.
No full map-cache allocator/compaction fixture, private map-streaming replay,
rendered-pixel or ordinary-play evidence is claimed for this helper increment.


## Map-model page allocation and compaction (2026-11-16)

`src/game.exe/map_model_cache.c` recovers the complete 1,824-byte `80047750`
routine. The private JP `jp-controllers/c/80047750.c` export supplied an analysis
seed; retail disassembly establishes both nested searches, signed widths, call
order, coordinate spacing, relocation and failure/retry behavior. The C source
is newly written from those verified operations, with no generated decompiler
code or binary bytes imported. Its surrounding model/storage helpers retain the
provenance recorded above. T1 WORLD.C was previously reviewed read-only; no shared
T1 implementation identity is asserted for this T2 page cache.

`tools/check_map_models.py` extends its existing owned-state/model/ABI fixture.
Explicit layout and move plans independently specify compaction outcomes, including
an allocation that returns 0x6000 after moving the final block and succeeds on
retry. Actual SDK copies, model initialization/rebasing, coordinates and rotation
run against retail and rebuilt instructions. Full fixed storage and ownership
regions are compared; synthetic malformed nonpositive byte sizes expose the SDK
copy's signed-count behavior. These checks do not establish disc streaming,
rendered output or ordinary play, and import no assets or captured data.


## Map texture resource selection (2026-11-16)

`src/game.exe/map_textures.c` recovers `80047fbc` (400 bytes), using the private
JP export at `jp-controllers/c/80047fbc.c` as an analysis seed and retail instructions
for the actual signed/unsigned comparisons, path operations, resource calls,
ResidentMap handling and depth sampling. The adjacent `800482f4` mission loader
corroborates the resident marker and shared path. `8004c764` verifies the six
short background-color fields after distance/flags in the 20-byte settings
record. Those exports were consulted read-only; generated C and asset bytes are
not imported. T1 WORLD.C remains contextual reference rather than a claimed
matching implementation for this T2 loader.

`tools/check_map_resources.py` reuses the existing instruction/ABI, owned-memory,
TIM generator/palette expectation, graphics upload boundary and heap layout.
The graphics file boundary now accepts a provider callback so two independently
owned archives can be returned in one call sequence. Real bundle relocation and
freeing run, including final coalescing. Controlled configuration mutations
establish reload order. This is CPU/ABI evidence with synthetic resources; no
captured data, disc files or ordinary-play framework is added.


## Complete mission map initializer draft (2026-11-16)

`nonmatching/game.exe/map_load.c` reconstructs all of `800482f4..80048e5c`
(2,920 bytes). The private JP `jp-controllers/c/800482f4.c` analysis seed and
retail instructions establish layout widths, path edits, fog/background setup,
sequence gates, bounds, resident release and packed/direct cell loading. The
streaming consumers at `8004bcc0` and `8004be14`, and the world renderer at
`8004c764`, corroborate the named map state. The PC reference checkout was read
at `e365f77e930781c51f749a3562a01f98195d7203` for this review; it was not modified.
The earlier `DeathVoiceMode` label at `8008eb66` is corrected to MapStreamingBusy
in both recovered audio consumers. Original T2 symbol names are not available.

The draft uses the normal compiler profile. All bytes except three instructions
match: subtraction of the three layout header records is scheduled ahead of two
independent dimension loads. It remains outside matching C coverage. The complete
algorithm is readable scalar C, with no register pinning or padding.

`tools/check_map_loading.py` reuses existing map/model/texture/ABI expectations
and owned state. It runs real string formatting, raw color conversion, model
setup/SDK coordinates, recovered cache/release helpers and the raw streaming
reset path. Files, model allocation/free and object initialization are supplied
boundaries. Independent window calculations and specified resident/cache layouts
check full state, retained bytes and call order; controlled sequence/settings
mutations establish reload timing. SDK formatting's internal memmove calls are
excluded from the event list because their decimal fields live on the stack;
the resulting path bytes and file/pack requests are checked. These synthetic
fixtures establish no disc transport, active streaming, GPU output or ordinary
play, and add no assets or captured data.


## Streaming audio and XA controls (2026-11-16)

`src/game.exe/map_stream_audio.c` recovers the complete 340-byte `8004bcc0`
routine from the private JP controller export and verified retail instructions.
`src/game.exe/xa_control.c` recovers the three adjacent game-level controls at
`80016fec..800170c0` (212 bytes), using direct disassembly. Reviewed private
`80016c68` and `80016df8` exports establish the retained track pointer, XA state
and VSync callback roles. Those playback bodies remain raw dependencies. The
save-state music-volume field was already reviewed; no new asset or data import
is involved. Mission-statistics byte zero remains an unnamed mode field until
broader callers establish a reliable semantic name.

The existing private SDK listing names `80077840` SsSetSerialVol; its ABI was
checked against T1 `include/psxsdk/libsnd.h` at the recorded T1 revision, with
the retail callers verifying the mono-to-stereo argument mapping. Existing CD
and VSync declarations are reused. No T1 game-level XA function identity or SDK
source recovery is asserted by this increment.

`tools/check_map_streaming.py` reuses the map-model/owned-state and saved-register
instruction fixtures. Independent fade/timer expectations include short wrapping
and a complete sustained delay. Hardware volume, VSync registration and CD commands
are supplied; actual XA controls run and their intermediate state is checked at
every boundary. Controlled callback mutations establish sampling/order without
claiming interrupt timing, audible output, disc transport or ordinary play.


## Complete map-cell streaming updater (2026-11-16)

`src/game.exe/map_stream.c` recovers all 2,384 bytes at `8004be14..8004c764`.
The private JP controller export supplied an analysis seed; direct retail review
establishes signed cell arithmetic, release order, scan priorities, XA handoff,
fixed-buffer reads and pending-state publication. `8004b53c` establishes the
view-bound globals from camera position/direction, map-specific vertical bounds
and dimension clipping. Its culling/projection body remains unrecovered. All
reference files were read-only; no generated source or original data is imported.

The apparent lower-Y ternary edge is corroborated by the retail branch delay
slot and by separately compiling the readable C with the pinned toolchain: map
four stores lowerY - 1 even on the nonpositive branch, while retaining lowerY for
the first loop comparison. This is explicitly covered as original behavior,
including a negative cell index and an empty vertical range. No source-level
clamping or unrelated compiler flags are added to conceal it.

`tools/check_map_cells.py` reuses existing model/cache/release expectations,
owned-state/ABI fixtures, SDK string execution and `check_files.cd_poll_stubs`.
Independent window and priority calculations compare complete owned cache/model,
file/global and path state. Isolated cases supply begin/poll replies; sustained
lifecycle cases execute the recovered begin/poll functions with controlled CD
responses and supplied file lookup, then actual cache/model setup. A coupled XA
handoff uses the recovered fading and stop controls. These are CPU ownership and
algorithm checks, not interrupt-timing, physical transport, rendered pixels or
ordinary-play evidence.


## Complete story map initializer draft (2026-11-16)

`nonmatching/game.exe/map_story.c` reconstructs `80048e5c..8004a160` (4,868
retail bytes) from direct retail disassembly. The private event-module exports
`jp-event/c/800d1150.c` and `800d1c78.c` establish the caller, EVT header pointer
and region table at the script-relative offset stored at byte 68. The main-image
routine establishes the six bounds at header bytes 24..47 and the nine 20-byte
resource override rows. The reviewed prefix agrees with the independent parser
in the PC checkout's `crates/tenchu-assets/src/tenchu2/story.rs`, read at
`e365f77e930781c51f749a3562a01f98195d7203`. Later header fields remain outside the
new type. No original asset contents or generated decompiler output are imported.

The draft compiles to 4,792 bytes under the normal profile; loop rotation,
register allocation/spilling and the shared layout-count scheduling still differ.
It remains outside matching coverage. This review also corrects the earlier
HiddenMissionCode alias in `actor_normal.c`: `8008ea98` is ModelDepthLimit, shared
by map initialization and rendering. The map-eight trigger writes 1,750 to that
draw-distance field. The rename changes no compiled bytes.

`tools/check_map_story.py` reuses the mission loader's owned-resource preparation
and actual string/color/model/cache/release execution. Synthetic EVT headers,
region rows and override tables check the complete original, rebuilt and separately
compiled draft. Cases cover single/multiple-region decisions, the two-X-field
terminator, first-match overrides including unknown targets, resident retention,
signed/unsigned bounds, short narrowing, alternate fog/background sequences,
missing cells and late resource/settings sampling. File acquisition, model heap
acquisition/release and object initialization remain supplied boundaries. This is
CPU state, call-order and ABI evidence, not GPU output, physical-disc transport or
ordinary-play validation.


## Nearby map visibility and distance (2026-11-16)

`src/game.exe/map_nearby.c` recovers `8004b0d4..8004b46c` (920 bytes), using
retail instructions and the private JP `jp-controllers/c/8004b0d4.c` analysis
seed. The caller at `8004b53c` clears model header words, marks models around the
camera actor or story view target, then applies culling to unmarked models. This
establishes the visibility meaning of the reused header signature word. Grid
rounding retains half-cell ties toward zero; only the flattened signed-short
cell index is checked. A loaded cell marks itself and the following cell when
available; a missing/unallocated cell tries the preceding cell. These adjacent
indices can cross rows. Page values other than -1 are accepted without validation.
The recovered source preserves those decisions and compiles exactly.

`src/game.exe/map_distance.c` recovers the separate 208-byte length helper at
`8004b46c`. Its normalized instructions are the same as the previously recovered
`GetVectorLength`; only the internal jump address changes. The world-renderer
callers at `8004b53c` and `8004c764` establish its scope. Both retail copies retain
signed abs overflow, arithmetic rescaling and wrapped square accumulation. A
shared inline C helper changed the pinned compiler's argument/register allocation,
so the small scalar body remains separately defined at both retail entry points.
T1 WORLD.C::IsVisible at the recorded T1 revision was reviewed for context; its
single-point/radius algorithm is different and is not substituted for T2 culling.

`tools/check_map_visibility.py` reuses the owned-memory and saved-register fixture.
An independent magnitude/remainder rounding model checks 621 cases, including
half-cell neighbors, signed narrowing, map-four height, inactive slots, all high
cell flags, adjacent-cell selection, degenerate dimensions/counts and full-width
coordinate overflow. Complete owned state and guards agree with retail/rebuilt
code. The geometry fixture now checks 345 vector cases at each of the two actual
length entry points. Neither check asserts GPU output or ordinary play.


## Complete map view-window and culling update (2026-11-16)

`src/game.exe/map_visibility.c` recovers all 1,924 bytes at `8004b53c..8004bcc0`.
Direct retail review and the private JP `jp-controllers/c/8004b53c.c` seed establish
the eight direction windows, camera-actor versus story-target choice, resident-map
four/nine vertical exceptions, distance gates and screen-predicate arguments. The
retail renderer at `8004c764` consumes these visibility words and invokes streaming;
`8004be14` consumes the published bounds. No raw export or original table contents
are imported. The reviewed eight-row table is still supplied by the user's image.

`include/gte_matrix.h` expresses the routine's 64 bytes of SDK-style inline GTE
matrix loads, reviewed directly against the original control-register writes.
The declared scratch registers/clobbers describe the actual hardware interface;
ordinary C selects all game-state registers. The translation matrix is zeroed,
and the rotation is loaded from `800ceef8`. These inline instructions remain
identified within the C text count, distinct from handwritten function coverage.
The first clear loop, direction index and cell index share their source counter;
center coordinates become upper bounds before separate scan counters are used.
This reproduces the normal compiler's register allocation without exceptional flags.

`tools/check_map_culling.py` reuses the existing nearby owned-state preparation,
ABI machine, scalar trigonometry and SDK square-root instruction handling. It runs
actual nearby marking and distance helpers; GTE matrix-control writes are observed
and the screen-projection predicate is a supplied boundary. Its 213 cases cover
all direction sectors, alternate-mode narrowing, map-four transition thresholds,
map-nine lower clipping, short versus full-width bounds, distance/shrink thresholds,
signed abs/multiply wrapping and predicate-return narrowing. All active header
words must be cleared before nearby marking. Full cache/header/camera/global state,
guards, matrix write order/retained controls, distance/projection calls and ABI agree
with retail/rebuilt code. This is selection/CPU evidence, not actual RTPT projection,
GPU pixels or ordinary play. The latter projection routine remains to be recovered.


## Map-cell screen predicate (2026-11-16)

`src/game.exe/map_screen.c` recovers the full 3,956-byte span at
`8004a160..8004b0d4`, reviewed against retail instructions and the private JP
`jp-controllers/c/8004a160.c` analysis seed. The recovered culling caller supplies
narrowed camera-relative coordinates and distance-dependent screen limits.
The routine constructs 36 SVECTOR samples in scratch memory: the center, eight
inner corners and three outer nine-point planes. Map four changes only the
vertical sample spacing. Twelve unrolled projection triples return on the first
inclusive XY hit, with no depth test. Scratch padding and cached limits are kept.

The descriptive `ProjectThreeVerticesGte` symbol identifies the raw SDK entry at
`80070d80`, verified from its six COP2 loads and RTPT command. It is not the
full-ABI RotTransPers3 at `80070340`. `include/gte_projection.h` expresses the
three hardware screen stores per triple; their 144 bytes are identified within
C text, separate from handwritten function totals. No game-register pinning,
compiler-specific padding or modified build flags are used. Lexical do/while
macro wrappers alter GCC scheduling; direct private statement macros reproduce
retail allocation and delay slots exactly.

`tools/check_map_screen.py` extends the existing projected-triangle fixture's
bounded COP2 I/O to scratch memory. An independent product-grid model checks
sample coordinates and untouched padding, every early-return triple, cached
limits/map spacing, signed narrowing, random screen replies, guards and ABI.
Eight full culling/screen handoffs run the real nearby, distance and screen
instructions. Original and rebuilt results agree in all 291 screen and eight
coupled cases. RTPT outputs are supplied; this is CPU/GTE-interface evidence,
not full GTE projection, rendered pixels or ordinary-play validation. Existing
software and batched projection checks pass after the shared hook extension.


## World renderer draft and map cleanup (2026-11-16)

`nonmatching/game.exe/map_draw.c` reconstructs `8004c764..8004ce34` from the
complete retail listing and private JP `jp-controllers/c/8004c764.c` analysis seed.
The already recovered visibility, streaming, distance, color-bank, model and
rotation implementations establish its callee/data types. `SavedModelColorTables`
red bytes at entries 200 and 255 supply the animated palette endpoints; the last
eight entries are written through the currently selected color-bank pointer.
The raw private export omits the actual scratch-stack switch and is not copied.
The existing reviewed scratchpad macros express its 24 inline assembly bytes.
T1 WORLD.C::DrawConstruction was reviewed at the recorded T1 revision, but its
bucket/slot architecture differs and no T1 implementation was substituted here.

The renderer also selects map-object drawing (`80051410`), contact handling
(`8004e124`) and action updates (`8005d78c`), named descriptively from the reviewed
caller and the corresponding private JP analysis seeds. These callees remain
unrecovered in this increment. The SDK GsSetRefView2 address/ABI is corroborated
by the prior JP function inventory and the shared GsRVIEW2 layout. The C draft
emits 1,736 of the retail 1,744 bytes; the final blue-threshold branches still
have scheduling/register differences. It is excluded from matching coverage.

`src/game.exe/map_free.c` recovers the adjacent exact 68-byte wrapper at
`8004ce34`. It releases background, second background and backdrop in order,
then invokes the independently identified object cleanup at `8005151c`. It
neither clears those pointers nor releases the fixed map-model cache here.

`tools/check_map_draw.py` reuses the owned-memory, ABI, math, rotation and heap
fixtures. Its 352 renderer cases check relative/full views, sky/depth restoration,
mode selection, signed slot state, exact -1 draw rejection, sticky loaded state,
seed/palette evolution, blue-threshold quirks, wrapping and callback-time changes.
Only the original scratch-stack save is permitted outside the supplied culling
boundary. Four cleanup cases execute the real model/free wrappers and allocator,
checking coalescing, null/duplicate handling, retained search pointer and release
order. All cases agree across retail/rebuilt/draft. GPU/view setup, culling,
streaming and object bodies are supplied boundaries; no full rendered frame,
physical-disc streaming or ordinary-play validation is claimed.


## Map-object dispatch and resource cleanup (2026-11-16)

`src/game.exe/map_object_dispatch.c` recovers `80051410..800515b0` as 268-byte
DrawMapObjects and 148-byte FreeMapObjects. The full retail listing and private JP
`jp-controllers/c/{80051410,8005151c}.c` are the analysis evidence. The existing
ActorCollision/Actor/ModelPart layouts, iterator, collision-removal, actor-burn,
positioned-sound and allocator implementations supply the verified shared types.
No compiler exceptions or assembly were needed; the first complete scalar draft
matched both functions.

Private JP `8004f750.c` and its actual stores establish `MapFlameContact` at
`800c6268` and `PreviousMapFlameCollision` at `8008e95c`: flame drawing periodically
registers the shared contact and packs its index into the object's phase field.
The next object dispatch consumes and removes it. `8004ce78.c` corroborates the
count/pointer names used by cleanup and its separate retained dimension records.
Static/dynamic/action structures are forward-declared in `include/map_object.h`;
only reviewed pointer ownership is claimed here. Names remain descriptive, not
recovered debug symbols.

`tools/check_map_objects.py` reuses existing owned-memory, ABI, collision and heap
fixtures. All 175 contact-dispatch and sixteen cleanup cases pass original and
rebuilt instructions. The contact fixture executes actual iterator/removal code
and checks signed global/counter behavior and complete table/actor state. The
cleanup fixture checks actual heap layout/coalescing, callback-time count/pointer
sampling and two complete background-plus-object release calls. Burns, positional
sound and static/dynamic drawing are supplied boundaries, independently tested
where their implementations are already recovered. No GPU, audible output or
ordinary-play result is claimed.


## Complete map-object initialization (2026-11-16)

`src/game.exe/map_object_load.c` recovers `8004ce78..8004dea0` (4,136 bytes).
The retail listing is the final authority; private JP analysis seed
`jp-controllers/c/8004ce78.c` and neighboring contact/drawing bodies identify
the record strides, shared counts/pointers, archive ownership and state fields.
The PC repository's `crates/tenchu-assets/src/tenchu2/level/objects.rs` and
`crates/tenchu-assets/src/tenchu2/effects.rs`, at revision
`e365f77e930781c51f749a3562a01f98195d7203`, independently corroborate OSD variants,
record layout and the eight scenery texture images. The existing EVENT-to-GAME
story-layout investigation establishes why the alternate flag must be sampled
before selecting each file. No generated export or asset data is imported.

`include/map_object.h` now gives the reviewed static/dynamic/action, bounds and
layout-row structures. `8004f27c` independently indexes sprite groups at
`800c6138` and `800c61c8`; loader order/attributes establish their initialization.
The separate sprite at `800c6238` is preserved. Field/function names are
descriptive, with unreviewed action padding still marked unknown. Existing
matching model, resource, scalar geometry and allocator implementations provide
the shared types and dependencies. No T1 identity or debug-symbol claim is made
for this T2-specific initializer.

The C source preserves independent OSD/archive selection, archive-count model
creation, OSD-count allocations, signed half-height publication, retained model
data, zero-length allocations, RNG phase selection and all coordinate narrowing.
Dynamic X displacement is computed before cosine but stored afterward; its Z
and Y bounds and position values are then sampled. The kind-nine Y override,
unchecked signed-short cell lookup, previous-layer fallback and final flame
contact reset are retained. Height/index scalar reuse and vector translation
accesses reproduce the pinned compiler's allocation. Action parameter loading,
state clearing and loop-body row advancement reproduce the final instruction
schedule. No game-register constraints, compiler barriers, padding or exceptional
toolchain settings are used.

`tools/check_map_object_loading.py` extends the existing owned-state, graphics,
model, heap, RNG, scalar-math and ABI fixtures. Its 174 cases run real string,
bundle, TIM, sprite-template, model creation and allocation/free code across
retail, rebuilt and separately linked source instructions. Synthetic files and
complete memory expectations cover variant thresholds, callback-time sequence/
flag/bounds changes, resource lifetime, empty/count-mismatched model archives,
signed height extremes, all three record families, wrapping cells and guards.
The existing GPU/file boundary supplies acquisition and uploads/synchronization;
this does not establish physical disc I/O, pixels or ordinary play.


## Object collision registration and removal (2026-11-16)

The exact 80-byte `src/game.exe/map_object_collision_remove.c` and complete
`nonmatching/game.exe/map_object_collision.c` reconstruct `8004dea0..8004e124`.
Retail instructions and the private JP `jp-controllers/c/{8004dea0,8004e0d4}.c`
at PC revision `e365f77e930781c51f749a3562a01f98195d7203` establish the behavior.
`80050db8` supplies their dynamic-object draw/cull callers. The newly recovered
120-byte object and 12-byte bound records, existing collision table layout and
reviewed SetModelPartCollision interface supply the types. Names are descriptive.

Registration uses a full integer object index, a narrowed allocation result,
ordered cosine/sine products and signed-short extents. No absolute-value bounding
box is substituted. The shared owner field holds an object pointer for these
object contacts. The actual removal helper checks only index < count and part
index != -1; it has no nonnegative-index requirement. The registration draft is
four bytes short because the pinned compiler omits the final redundant 16-bit
mask before the 6/7 type-range test. Register allocation and preceding operations
match; branch addresses also shift with the missing word. No padding, register
constraints or compiler exceptions were introduced, and this draft remains
outside matching C coverage.

`tools/check_map_objects.py` reuses its owned-state/ABI machinery and existing
collision/scalar-math implementations for 333 additional cases. Actual allocator,
removal and trigonometry execute; callbacks mutate only controlled owned state
at their observed entry boundaries. Tests cover signed/negative extents and
angles, flag types, sentinel distinctions, full-width/wrapped indices, last-slot
allocation, idempotence, complete register/remove cycles and pointer/field
resampling across the four trigonometric calls. Complete memory and call order
agree across retail/rebuilt and independently linked registration source. This
does not establish collision-driven ordinary play or GPU output.


## Mission object contacts and action lookup (2026-11-16)

`src/game.exe/map_object_contacts.c` reconstructs `8004e124..8004f168` (4,164
bytes), including its 84-byte jump table at `80012c2c`. The 168-byte helper at
`8005e110` is `src/game.exe/map_object_find_action.c`. Both match exactly. Retail
instructions and private JP `jp-controllers/c/{8004e124,8005e110}.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` establish the control flow; the current
verified object loader/layout, collision iterator, model-fragment interface and
terrain node structures establish the types. Names are descriptive. Existing T1
model/collision knowledge was reused through these reviewed declarations and
fixtures; no unverified T1 object handler was substituted for this T2 behavior.

The handler preserves door/action activation, fragment bounds and timing,
explosion and player-switch predicates, conditional drop RNG, terrain changes and
all global reloads. The second projectile exclusion in the explosive-object case
uses the outer object index, as confirmed by `8004edb0..8004edd0`. Player switch
exclusions test complete bit patterns. The full four-word translation copy includes
its trailing word; the span-vector pad remains untouched. Lookup narrows both
arguments, selects the first matching row and retains the negative-count result
of zero. Zero count and exhausted positive searches return -1.

`DropHeldActorItem`'s second parameter was corrected from short mode to VECTOR
*position. Its retail body `8005b800..8005b88c` copies a supplied vector or obtains
the held-item position when an actor and null position are supplied. Recovered
actor callers already passed zero and remain byte-identical; object destruction
supplies the translated position pointer. This review does not claim the unrecovered
item-creation body as matching C.

The ordinary branch scopes, signed packed-target promotion and shared integer
temporary reproduce register allocation, narrowing and tail sharing with the
pinned compiler. There are no compiler-only barriers, register constraints,
padding or exceptional flags.

`tools/check_map_object_contacts.py` extends the existing owned-state MIPS,
collision, geometry, RNG and ABI fixtures with 765 contact and 225 action-lookup
cases. Retail/rebuilt/independent C execute actual iteration/removal, lookup,
alert updates, random generation and scalar math. Complete state/guards, call
arguments and order cover all switch arms, packed/signed edges, masks, repeat
contacts, drop outcomes, callback-time mutations and retained fields. Rumble,
sound, fragment/explosion/item creation and terrain queries are supplied boundaries.
This is bounded CPU/state evidence, not hardware effects, pixels or ordinary play.


## Object screen predicate and ambient timing (2026-11-16)

`src/game.exe/map_object_screen.c` is exact at `8004f168` (276 bytes), and
`src/game.exe/map_object_sound.c` is exact at `8004fa90` (240 bytes). Private
`jp-controllers/c/{8004f168,8004fa90,8004fb80}.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded the review; retail instructions
verify all branches, signed accesses, calling conventions and side effects.
`DrawStaticMapObjects` supplies both callers. The SDK helper at `80070d60` is
identified from its two LWC2 input words and RTPS command. It remains original
SDK coverage, distinct from recovered game C.

The projection helper reuses the reviewed PsyQ matrix-load conventions in
`include/gte_matrix.h`, originating from the T1 SDK reference recorded above.
The one-word SXY2 store added to `gte_projection.h` follows the same existing
screen-triple convention. These are 68 SDK inline bytes within the C function,
not game logic implemented with compiler barriers or register constraints.
The rest is ordinary C: signed-short input, scratch limits, retained pad fields
and inclusive XY acceptance independent of depth.

The ambient helper preserves sequence 128's random delayed phase, the shared
VSync timestamp, full integer kind comparison, short arithmetic and seven-bit
counter wrap. Store/reload order is observable when a phase aliases the global
timestamp and is retained. The timestamp is named PreviousMapObjectVSync from
these accesses and its static-object caller.

`tools/check_map_object_presentation.py` uses the existing MIPS/ABI, RNG,
owned-state and COP2 fixtures. Its 57 screen and 574 sound cases compare complete
owned state and event order on retail, rebuilt and separately linked source.
RTPS outputs are supplied while real matrix/input/screen transport executes;
VSync and sound calls are observed boundaries. Callback mutation, aliasing,
interleaved object counters and repeated wraps are included. The shared RTPT
vertex and map-cell checks still pass. This establishes bounded CPU/transport
behavior, not complete GTE arithmetic, GPU/audio output or ordinary play.


## Static object drawing and culling (2026-11-16)

`src/game.exe/map_object_static.c` is exact at `8004fb80..800503b0` (2,096 bytes).
The private JP `jp-controllers/c/8004fb80.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded the control-flow review. Retail
instructions, the recovered object loader's 24-byte static records, the camera
view, model/collision layouts and existing map length/geometry implementation
establish the types and arithmetic. Existing verified model-coordinate and
rendering interfaces carry forward the T1-derived SDK conventions recorded above;
this T2 static-placement routine is reconstructed from its own instructions.

The exact source preserves wrapped distance arithmetic, signed absolute-value
behavior, original pitch/near-object thresholds, integer facing acceptance,
sound exceptions, effect dispatch and short screen coordinates. The reviewed
animation helper at `8004f27c` takes a third kind argument. Its caller leaves 3/5
in a2 at `8004ffb8..8004ffc0`, and the callee tests it; the private caller decompile
omits this argument. The tall-model draw-mode update is an OR, confirmed at
`800500a8..800500bc`, not the private output's constant assignment. Model transform
publication retains pointer and kind reloads between writes and after callbacks.

`tools/check_map_object_drawing.py` reuses the instruction/ABI, owned-state,
geometry, model, ambient timing and COP2 fixtures. Its 424 static cases and five
coupled screen cases run actual length, scalar SDK rotation, coordinate updates,
ambient RNG/VSync handling and selected screen-predicate transport. Memory/call
expectations cover all dispatch arms, pitch/range/facing gates, signed wrap,
short/height limits, cached view values, mutable pointers/counts/kinds, matrices,
retained fields and guards across retail/rebuilt/independent C. Model/effect
submission, VSync samples and RTPS outputs are supplied boundaries. This is CPU
behavior evidence, not GPU/audio output or ordinary play.


## Placed-object sprite animation and flame contacts (2026-11-16)

`src/game.exe/map_object_{animation,sprite,flame}.c` reconstruct the exact retail
spans `8004f27c..8004f57c`, `8004f57c..8004f750` and `8004f750..8004fa90`.
Private JP `jp-controllers/c/{8004f27c,8004f57c,8004f750}.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded the review. Retail instructions,
static/dynamic callers, the verified object loader and collision dispatcher
establish the types, template indices and phase/contact semantics. Existing
verified model-coordinate, sprite and collision interfaces reuse the T1-derived
SDK declarations and scalar rotation conventions recorded above. No unverified
T1 game algorithm is substituted for these T2 routines.

The animation helper distinguishes full integer kind 3, not just its low halfword.
Secondary animation scale starts at 3082. Color reads use unsigned low-byte phase;
rotation reloads the signed halfword after projection. Flame scale has signed
height branches and wrapped products; contact timing proceeds independently of
screen acceptance. The shared part is acquired only for pad -1, retains untouched
coordinate fields, and uses a saved integer sentinel across UpdateModelPart.
All three scale paths narrow to signed halfword before negative saturation.

`tools/check_map_object_sprites.py` reuses the existing owned-memory MIPS/ABI,
model, sprite and object-contact fixtures for 405 sprite/animation cases, 274
flame cases and a complete flame-to-dispatch-to-reuse cycle. Retail/rebuilt/
independent C execute actual memset, rotation, registration, iteration and removal.
Full state and call expectations include phase wraps, overflow/traps, short
scales, template retention, callback mutation and the contact's original placement.
Projection/sprite submission and actor burn/sound are supplied or observed
boundaries. These checks establish bounded CPU behavior, not rendered pixels,
audio output or ordinary play.


## Dynamic object drawing and kind-14 breakage (2026-11-16)

`src/game.exe/map_object_dynamic.c` is exact at `80050db8` (1,624 bytes), and
`src/game.exe/map_object_breaking.c` is exact at `800509bc` (1,020 bytes).
Private `jp-controllers/c/{80050db8,800509bc,800503b0}.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded the reconstruction. Retail
instructions and the verified object loader/contact/static-drawing paths establish
types, branch predicates, sampling order and model/collision interfaces. Existing
T1-derived SDK geometry conventions are reused through already reviewed code.
No T1 object behavior was assumed equivalent without T2 instruction evidence.

The dynamic renderer's division by four rounds toward zero; the static renderer
uses a signed shift. State advancement precedes culling. Kind-18 flame position
includes the fourth contact-translation word and selects among 768/1024/1280/1536
scales using signed height offsets. Model index and cell visibility are resampled
after projection, while the current object pointer survives callbacks.

The +108 field is a kind-14 attacker/remnant union. Contact dispatch stores the
attacker, `800503b0` consumes its rotation and returns a model, and breaking stores
that model back. The creation call's object argument is live in a0, verified at
`800509bc..800509e8`, despite being absent from the private caller decompile.
The temporary model header's first word carries the saved full yaw. Construction
and resource release are reviewed interfaces here, not newly counted C bodies.

`tools/check_map_object_dynamic.py` reuses the existing model/screen/owned-state,
collision, scalar-math and ABI fixtures. Its 270 dynamic and 153 breakage cases
compare retail/rebuilt/independent C, including 81-tick direct and 82-tick coupled
lifecycles. Registration, removal, trig and coordinate rotation run normally;
owned callbacks exercise pointer/count/type/state/yaw resampling. Checks include
complete state/guards, arithmetic/short boundaries, model/cell invalidation,
creation and impact timing, final removal and all placed-flame arguments.
Presentation, sound and remnant creation/release are bounded interfaces. This
is CPU behavior evidence, not rendering or ordinary-play validation.


## Broken-object remnant ownership and geometry (2026-11-16)

`src/game.exe/map_object_remnant.c` exactly replaces `800503b0..8005087c`,
containing the 1,132-byte constructor and 96-byte release function. Private
`jp-controllers/c/{800503b0,8005081c}.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded the review. Retail instructions,
the actual breaking caller, owned heap, model/header/face layouts and attacker
rotation establish the C types. Existing verified T1-derived SDK coordinate and
copy conventions are reused through current interfaces; this is T2 geometry logic.

The constructor owns four allocations and preserves exact 32/88/88-byte header,
root and part copies. It selects up to three faces using original source heights,
retains the constant face count of three, shifts signed byte offsets for all four
vertices and adjusts texture V bytes with original wrapping. Vertex Y replacement
occurs in the copied array only. Retained parent links are not automatically fixed.
The attacking actor remains live through part update and supplies its signed yaw
to the copied header before the caller replaces the attacker/remnant union.

`tools/check_map_object_remnant.py` reuses owned-memory/ABI, allocator, scalar
rotation and dynamic-object fixture components for 71 cases. Real creation,
memcpy, allocation/coalescing, rotation and cleanup execute on retail/rebuilt/
independent C. Expected heap transitions reuse the separately verified allocator,
while copied data, selected faces, UV changes, transforms, yaw and event sequence
have explicit state expectations. Cases include actual breaking-caller handoffs,
callback mutations, zero/negative face counts, short offsets, missing eligible
faces, retained allocation bytes, invalid/duplicate release pointers, null release
and complete guards. Model drawing is observed at its interface. These are bounded
CPU/resource checks, not GPU rendering or ordinary-play validation.


## Mission object-action dispatcher (2026-11-16)

`src/game.exe/map_object_actions.c` is exact at `8005d78c..8005e110` (2,436 bytes)
and owns the 22-entry/88-byte table at `80012fb0`. Private JP
`jp-controllers/c/8005d78c.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded the review; the retail table,
all target blocks and call arguments were independently inspected. The verified
object loader/contact handler, dynamic object layout, terrain nodes and fragment
interface establish types. T1-derived SDK declarations are reused only through
already reviewed engine interfaces; action behavior comes from T2 instructions.

The full switch domain includes inactive cases through kind 21. Door targets are
packed unsigned bytes, while loop counters and object target indices retain their
original integer/short behavior. Collapse actions clear activation before running,
read TerrainCurrentNode rather than TerrainLastNode, and publish action-count low
byte material. Their shared fragment bounds at `800c6a30` are distinct from the
contact handler's bounds at `800c6118`. Rolling behavior retains signed wrapped
height/position arithmetic, the negative-sentinel distinction and source ordering.
Ordinary integer temporaries and explicit contact-vector access reproduce the
load/store and register allocation without padding, barriers or compiler flags.

`tools/check_map_object_actions.py` extends the existing contact/owned-state/ABI
fixture for timers, paired doors, collapse and rolling sequences. Original,
rebuilt and independently linked source compare complete memory/guards and call
order under narrowing/overflow, repeated activation, callback mutation and shared
state. Actual alert publication executes; terrain height/node replies, sound,
rumble and fragment construction are explicit supplied/observed boundaries.
These are bounded CPU behavior checks, not a new raw-input framework, emulator
ordinary-play replay or rendered output.


## Item ownership and pickup constructors (2026-11-16)

`src/game.exe/item_pool.c` covers `800533ac..80053534` (116/136/60/80 bytes),
and `item_pickups.c` covers `8005b65c..8005b98c` (280/536 bytes). Private JP
`jp-controllers/c/{800533ac,80053420,800534a8,800534e4,8005b65c,8005b774}.c`
at PC revision `e365f77e930781c51f749a3562a01f98195d7203` supplied analysis seeds.
Every retail body, shared layout, call argument and return was reviewed against
instructions. The already verified effect-pool and model/collision interfaces
provided local patterns. T1 `src/main.exe/ITEM.C` / `ReqItemDrop` at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was compared read-only: its request,
slot, ground check and callback architecture differ, so no T1 item body was
transplanted. Shared SDK matrix/vector declarations remain the earlier verified
T1-derived interfaces.

T2 allocates 30 of 32 initialized 148-byte slots. The 140-byte allocation clear
starts at the slot header, preserving the two final payload words; exhaustion
recycles the oldest registered slot and clears twice. The expanded ItemObject
preserves the already used coordinate prefix and leaves unrecovered words named
by offset. Marker-pointer naming is supported by the colored-rice and teleport
consumers `80055528`/`8005a21c`, plus the map-display consumer `80058ae0`: the first
five track rice positions and the sixth stores the player's position. No consumer
body is claimed as C by this change.

The two pickup constructors retain full four-word position copying, model-part
selection, original RNG use, signed shifts/height subtraction and collider
ownership. The full integer dropped-item input, narrowed stationary item, signed collision
result and payload-pointer returns are verified by instructions. A shared owner assignment for both actor
placement paths gives the exact register allocation with no padding, pinning,
barriers or special options.

`tools/check_item_pool.py` uses the existing instruction machine and owned-state
helpers for pool and constructor checks. Allocator/list operations, RNG, scalar
SDK trigonometry, memset and collision allocation/removal execute directly.
Independent expected states cover complete records/guards, list order, free
cursor, stale tail retention, recursion, malformed empty exhaustion, duplicate
registration, arithmetic edges and callback data changes. A full creation,
recycling and cleanup sequence exercises constructors with the actual pool.
Terrain and model-world-point replies remain explicit bounded inputs. These are
CPU/resource checks, not GPU evidence or ordinary-play replay.


## Item motion and shared model drawing (2026-11-16)

`src/game.exe/item_motion.c`, `item_scaled_motion.c` and `item_draw.c` exactly
recover `8005ad28`/812, `8005b054`/968 and `8005b41c`/288 bytes. The corresponding
private JP `jp-controllers/c/*.c` exports at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded instruction review. Previously
verified T2 item/model/collision layouts and the T1-derived SDK VECTOR/SVECTOR/
MATRIX declarations supply types; no T1 gameplay body was imported. The retail
scalar operations and callers establish separate scaled/unscaled motion semantics.

Arithmetic, stores and callbacks preserve source ordering. The scaled routine's
missing-ground path retains an unchanged-Y store after zeroing the scale, its
landing branch keeps the vertical pad, and the splash's Z calculation reads X
velocity. The unscaled variant instead adds gravity to velocity and clears it
on landing, with different missing-ground comparison and wall-hit behavior.
Both preserve INT_MIN absolute-value wrap, water-node rereads, the four-word
previous-position copy and three-word ray-hit copy. Ordinary branch structure
and shared fields yield exact code with no instruction padding, pinning, barriers
or unusual compiler options.

Drawing establishes payload +112 as an SVECTOR rotation and +4 as motion flags.
It copies the whole contact part to model root and uses SDK ZYX rotation on the
first model part. Selection is resampled before submission. The otherwise unused
YXZ drawing variant at `8005b53c` remains unclaimed by this increment.

`tools/check_item_motion.py` extends the existing item/owned-state/ABI fixtures.
It checks 412 motion and 24 drawing cases, including complete owned state,
callback event/input order, overflow/threshold edges, water flags, retained pads,
multiple ticks and model-selection changes. Existing scalar SDK rotation supplies
an independently invoked component expectation; terrain/ray replies and effect/
model submission are bounded interfaces. Original, rebuilt and independently
linked C agree. No GPU pixels or ordinary-play capture/replay is claimed.


## Pickup handlers and selection refresh (2026-11-16)

`src/game.exe/item_pickup_control.c` exactly recovers thrown, collectible and
falling handlers `8005b98c`/276, `8005baa0`/844 and `8005bdec`/228 bytes. Private
JP `jp-controllers/c/{8005b98c,8005baa0,8005bdec,80051a94}.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied analysis seeds. Retail loads,
branches, arguments and indirect callback-table words at `80083f5c..80083f64`
establish the complete bodies. Actor, collision, item payload and SDK types reuse
already reviewed interfaces; no T1 gameplay body was transplanted.

Save-state +0x7bc is named selected_character using both the pickup's 30-byte
stock-row lookup and the campaign loader `jp-controllers/c/80066244.c`, which
copies it to CurrentCharacter. The pickup does not use the current-character
global for this particular availability gate. All actor filters, current-context
publication, byte quantity wrapping and callback-time rereads are retained.
Owner-guarded body collection, grenade explosion contacts and strict falling
clamps preserve their retail control flow.

`nonmatching/game.exe/item_refresh.c` is a full behavior-checked draft of
`80051a94`, producing 80 versus 88 bytes. The only current instruction gap is
argument-register move placement/redundancy; no padding or forced registers were
added. Its source is not counted as exact recovery.

`tools/check_pickup_control.py` extends the existing item/owned-state fixtures
with real collision iteration/removal, list/free-stack operations, notification
queue and alert publication. It compares retail, rebuilt and independently linked
C across actor/type/state/stock gates, byte wrapping, contact ownership, terrain
and position thresholds, multiple contacts, callback mutations and repeated
settling. Motion results, drawing, terrain replies, action/selection callbacks,
sound and explosions are explicit bounded interfaces. It does not claim full
renderer execution or ordinary-play capture/replay.


## Inventory selection and refresh (2026-11-16)

`src/game.exe/item_selection.c` covers CountActorItems `8005176c`/92,
FindActorItem `800517c8`/260 and SelectActorItem `800518cc`/456. The promoted
`src/game.exe/item_refresh.c` exactly matches `80051a94`/88. Private JP
`jp-controllers/c/{8005176c,800517c8,800518cc,80051a94}.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied analysis seeds; all bodies,
call arguments, loops, returns and global accesses were checked against retail
instructions. Previously verified actor and T1-derived SDK GsSPRITE declarations
supply layout. T1 `src/main.exe/ITEM.C` at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was consulted read-only; no T1 selection
body was transplanted and these descriptive names are not claimed debug symbols.

ItemIcons is the 36-byte sprite array at `800c6450`; ItemSelectionRow is the
GP-relative short at `8008e98c`. RGB writes, player-only highlighting, five-row
scrolling, the 21 inventory slots and output ordering are directly established by
instructions. SelectActorItem's direction input is full-width, correcting an
earlier short declaration without changing existing caller bytes. Plain integer
index locals and empty-first refresh control flow produce exact code with the
normal compiler profile. The consumption draft remains unclaimed.

`tools/check_item_selection.py` reuses the existing instruction, owned-state and
ABI helpers. It runs all four bodies on retail/rebuilt/independently linked C and
compares an independently structured expected state, complete guarded records,
returns and ordered calls. Cases include aliased count outputs, low-byte input
narrowing, negative/large counts, full-width directions, cursor overflow, invalid
selection sentinels, non-player selection, mutation at count/search boundaries and
complete depletion with real refresh calls. No external gameplay function is
stubbed by this selection fixture. These are CPU/state checks; rendered icons
and ordinary-play capture/replay are outside this evidence.


## Item aiming terrain traversal (2026-11-16)

`src/game.exe/item_aim_trace.c` exactly recovers TraceItemAim `80052628`/972.
The private JP `jp-controllers/c/80052628.c` export at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded review. Every branch and arithmetic
operation was compared with retail instructions; its caller `800529f4` establishes
the item-aiming role. The already reviewed local terrain ray/traversal code supplied
normalization and TerrainNode context. VECTOR/SVECTOR and SDK declarations retain
the earlier T1-derived provenance; no new T1 function was imported.

The shared result is ItemAimTracePosition at `800c62e0`. Unlike the terrain
traversal draft, this routine always queries surface mode, has no extra initial
height query and does not filter water transitions. It preserves the source
four-word copy, signed-short count loop, node-boundary jump arithmetic, source
division traps, current-node clearing and conditional one-step backtrack.
Straightforward loop/return structure matches under the normal compiler profile.

`tools/check_item_aim_trace.py` uses the existing SDK normalization and bounded GTE
hook, terrain-cell builder and owned-state/ABI helpers. Independently invoked SDK
components provide normalization/square-root results; an independent expected
state supplies the traversal checks. The source runs separately linked alongside
retail and rebuilt images, including explicit normalization and division trap
checks. Additional synthetic real-cell cases execute GetTerrainHeight itself.
No disc asset, capture or generated output is committed, and these bounded CPU
checks are not ordinary-play or rendered-reticle evidence.


## Item update, held models and exploration grid (2026-11-16)

`src/game.exe/item_update.c` exactly covers UpdateItems `800529f4`/2,488;
`item_held.c` covers ShowHeldActorItem `8005353c`/36 and HideHeldActorItem
`80053560`/12. The private JP `jp-controllers/c/800529f4.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied the analysis seed. Retail
instructions establish every body, shared global, signed width, callback argument
and reload. The two held-model helpers were read directly from retail instructions
and verified against their already recovered actor/item callers. No T1 function
body was imported. Existing actor/model/SDK types retain their prior provenance;
T1 `include/psxsdk/libgte.h` at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was consulted for SDK context.

HeldItemModel is `8008e980`, ItemAimTicks `8008ebb0`, ItemHandlers `80083efc`,
and ItemAimPosition `800c6968`. Exploration layers are eight-byte XYZ/packed-origin
records through `80083e9c`, scales at `80083d74`, and the mutable 20x15/three-byte-row
bitmap pointer at `8008e988`. These names describe reviewed behavior and are not
claimed debug symbols. The caller labels PlaceMissionItemUnlocks (`80051dac`) and
TraceGrappleAim (`8005bed0`) are supported by their reviewed private bodies/callers;
those bodies remain outside exact coverage in this increment.

The SDK Square0 declaration is established by its retail `80070cd0` body:
three vector components load signed-short GTE IR values, SQR(0) computes MAC values,
three words are stored, and the output pointer is returned. Its fixture hook
models only those transfers and that command. The full item dispatcher and
already recovered rotation/movement/overlay routines execute as instructions.

`tools/check_item_update.py` reuses existing instruction, GTE normalization,
owned-state, SDK component and ABI helpers. Expected state separately describes
held ownership, mutable callback traversal, aim feedback and inclusive exploration
marking. Complete guarded records and ordered observations agree across retail,
rebuilt and independently linked C, including complete show/update/hide sequences.
Mission-item placement, arbitrary item callbacks, world-space points, the two
trace replies and final model/sprite submission remain explicit boundaries.
This does not claim ordinary-play capture/replay or rendered output.


## Grapple targeting draft (2026-11-16)

The initial `nonmatching/game.exe/grapple_aim_trace.c` draft reconstructed TraceGrappleAim at
`8005bed0`/940. The private JP `jp-controllers/c/8005bed0.c` export at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded review; retail instructions and
its recovered UpdateItems caller establish the algorithm, pointer roles and
shared result GrappleAimTracePosition at `800c62f0`. No T1 body was imported.
That draft emitted 944 bytes with unresolved loop hoisting and register/scheduling
differences. It was promoted to exact shared source on 2026-11-24; the matching
resolution and trial-specific material gate are recorded below.

`tools/check_grapple_aim_trace.py` reuses the existing item-aim normalization/GTE,
terrain-cell, owned-state and ABI fixtures. Independently expected state checks
material transitions, slope widths, height bounds, aliasing, mutation timing,
postdecrement count behavior, wrapped arithmetic and normalization traps. Separate
real-cell cases execute retail GetTerrainHeight and compare full relevant state
across retail, rebuilt and independently linked draft code. This is bounded CPU
evidence, not ordinary-play or complete grapple behavior. No game data or generated
analysis is committed.


## Mission item unlock lifecycle (2026-11-16)

`src/game.exe/item_mission_unlock.c` exactly recovers PlaceMissionItemUnlocks
`80051dac`/440. `src/game.exe/item_unlock.c` covers PlaceItemUnlock
`8005a9ec`/320 and ControlItemUnlock `8005ab2c`/508. The private JP
`jp-controllers/c/80051dac.c` and `8005a9ec.c` exports at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` seeded placement/construction review;
the collection controller was recovered directly from retail instructions and
compared with the already recovered ordinary pickup path. Retail instructions
establish the second constructor argument omitted by the mission-placement export,
all field widths, call ordering and the continuing contact loop after removal.
No T1 body was imported.

MissionItemPlacements at `80083f70` contains four unsigned bytes (X/Y/Z/item);
MissionItemIndices at `80083fd0` selects a record for each map/character. These
are descriptive reviewed names, not debug symbols. Stock ownership and selected
character use the previously verified save-state layout. The unusual duplicate
map-13/character-2 placement and untouched local pad are retained.

`tools/check_item_unlock.py` extends the existing item pool and pickup CPU
fixtures. Actual ownership, collision iteration, notification and refresh
instructions run alongside an independent expected-state model. Terrain replies,
model drawing, action changes, selection and sound remain explicit boundaries.
Full buffers, guards, ABI and callback observations agree on retail, rebuilt and
independently linked C, including spawn/collect/recheck/reset and pool-exhaustion
sequences. These are bounded instruction checks, not ordinary-play evidence;
no game assets, captures or generated analysis are committed.


## Grapple launch and state helpers (2026-11-16)

`src/game.exe/grapple_launch.c` exactly recovers LaunchActorGrapple
`80054404`/956, GetGrappleStatus `800547c0`/36, ReleaseGrapple `800547e4`/32
and GetGrapplePosition `80054804`/12. The private JP
`jp-controllers/c/80054404.c` export at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied the launcher analysis seed.
Retail instructions establish all bodies, shared globals, exact arithmetic,
callback reloads and return values. Recovered actor/swimming callers corroborate
the API roles. No T1 function body was imported; existing SDK declarations and
model/item types retain their earlier provenance.

ActiveGrapple is `8008e970`, GrapplePointCount `8008e978`, GrappleTicks
`8008e97c`, and GrapplePosition `800c6430`. These are reviewed descriptive names.
The launcher's frame-dependent alternating angular variation, modified-X Z
calculation, signed overflow behavior and normalization traps are retained.
The same compiler profile matches without instruction scaffolding.

`tools/check_grapple_launch.py` reuses item ownership, fragment-effect cross
products, SDK normalization/trigonometry and owned-state/ABI helpers. The bounded
GTE OP(1) implementation models signed-short inputs and saved rotation-control
restoration while the surrounding SDK instructions execute. An independent launch
state model calls SDK normalization and trigonometry as separate components;
full records, callback observations and trapping state agree across retail,
rebuilt and independently linked C. World points and sound remain explicit
boundaries. Launch/status/release sequences do not establish flight, rendered
rope or ordinary-play behavior. No asset, capture or generated analysis is added.


## Grapple travel and rope geometry (2026-11-16)

The initial `nonmatching/game.exe/grapple_control.c` draft reconstructed ControlGrapple at
`80054810`/1284. The private JP `jp-items/80054810.c` export at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied the analysis seed; retail
instructions and the recovered launcher/dispatcher establish state fields,
ordered arithmetic, callback reloads and removal behavior. Two temporary-allocation
regions initially differed despite equal compiled size. The exact shared source
promotion on 2026-11-24 is recorded below; the body is now in src/game.exe.

`src/game.exe/grapple_rope.c` directly recovers DrawGrappleRope `80054d14`/404
and UpdateGrappleTrail `80054ea8`/476 from retail instructions. T1 SDK headers at
revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` were consulted for existing
LINE_G2/vector macros; no T1 function body was imported. Both functions match the
normal compiler profile. GrapplePoints at `800c6768` contains eight-byte signed
screen-coordinate/depth records; GrapplePullDirection is `800c6a10`. Names are
descriptive, not recovered debug symbols. The sample-64 alias into ItemAimPosition
and far-blue near-depth calculation follow retail code rather than corrected
rendering assumptions.

`tools/check_grapple_control.py` extends existing item ownership, grapple launch,
SDK arithmetic, line submission, owned-state and ABI fixtures. Independently
expected state covers wrapped flight/smoothing/pull math, callback mutations,
aliasing, normalization traps and complete launch-to-removal sequences. Actual
pool and SDK instructions execute with the existing bounded GTE implementation;
world points, projection and final rendering/effect/sound callbacks are supplied
or observed boundaries. Full records and ordered calls agree across retail,
rebuilt and independently linked C. This is CPU behavior evidence, not rendered
rope or ordinary-play capture/replay. No game data or generated analysis is added.


## Shuriken and kunai construction (2026-11-16)

`src/game.exe/shuriken_launch.c` recovers ThrowActorShuriken `8005356c`/516;
`src/game.exe/kunai_launch.c` recovers ThrowActorKunai `80053d64`/520. Private JP
`jp-controllers/c/8005356c.c` and `80053d64.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied analysis seeds. Retail bodies
and the already recovered actor/item callers establish identities, item/handler
numbers, geometry, ownership and collision fields. T1 `src/main.exe/ITEM.C`'s
ReqItemLaunch at revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed;
its request/flight/afterimage architecture differs and no body was imported.
The existing T2 PC `source_projectiles.rs` test and private `projectile-oracle.py`
were consulted for independent behavior boundaries and follow-up record reuse.

ItemObject offset 0x88 is a WeaponTrail pointer for these projectiles. The
positive/negative up-axis difference, matrix-column signs, initial speeds and
partial ownership on SDK normalization traps come from T2 retail instructions.
Both complete constructors match the normal compiler profile.

`tools/check_blade_launch.py` extends existing grapple SDK normalization/cross
products, item/collision ownership and effect-pool construction fixtures. The
expected state model preserves callback timing and separately tracks both pools.
Actual allocation, registration, collision and trail creation instructions run;
only world-space attachment replies are supplied. Complete records, guards, ABI,
ordered calls and SDK trapping state agree across retail, rebuilt and independently
linked C, including effect exhaustion and repeated item recycling. These checks
are not flight, rendered geometry or ordinary-play evidence. No copyrighted or
generated input is committed.


## Shuriken and kunai flight/contact drafts (2026-11-16)

`nonmatching/game.exe/shuriken_control.c` reconstructs ControlShuriken
`80053770`/1524; `nonmatching/game.exe/kunai_control.c` reconstructs ControlKunai
`80053f6c`/1176. Private JP `jp-items/80053770.c` and `80053f6c.c` exports at PC
revision `e365f77e930781c51f749a3562a01f98195d7203` supplied analysis seeds.
Retail instructions and the now-recovered constructors establish all fields,
thresholds, contact decisions, presentation callbacks and pickup/removal behavior.
The standard compiler emits the original text sizes, but an eight-byte stack
layout interval remains unresolved; no extra source object is invented to force
that interval. Neither draft is included in exact coverage. No T1 body is imported.

`tools/check_blade_control.py` extends existing item/collision ownership, grapple
SDK math, effect-trail and alert fixtures. Owned cases independently model complete
controller state, ring samples, callback reloads and normalization traps. Optional
replay consumes the existing private `jp-projectile-oracle.jsonl` generated by
`projectile-oracle.py`, whose boundaries were reviewed along with the PC
`source_projectiles.rs` consumer. The existing volume/MCD relocation helpers load
the user's terrain resources; actual terrain and scaled-motion code executes.
All 1,600 recorded post-update states and impact/sound/alert/water cues agree across
retail, rebuilt and independently linked C, with additional full owned-buffer,
callback-order and ABI comparisons. Projection outputs and final graphics/effect/
audio calls remain bounded; these are not ordinary-play recordings or pixel proof.
No private records, game assets or generated analysis are committed.


## Caltrop scatter and settling (2026-11-16)

`src/game.exe/caltrop_control.c` exactly recovers ControlCaltrops
`800553d0`/344. `nonmatching/game.exe/caltrop_spawn.c` reconstructs
SpawnActorCaltrops `80055084`/844 but emits 836 bytes under the normal profile;
speed-store forwarding remains unresolved and the draft replaces no retail text.
Private JP `jp-controllers/c/80055084.c` and `jp-items/800553d0.c` at PC revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied the analysis seeds. Retail
instructions, actor use sites and handler table entry two establish identities,
four-item allocation, animation-specific scatter and field/callback behavior.
The PC scalar `crates/tenchu-core/src/tenchu2/items/caltrop.rs` and existing
`caltrop-oracle.py` were reviewed as behavior references; no architecture or T1
function body was imported.

`tools/check_caltrops.py` extends the blade/item/collision, SDK normalization,
scalar trigonometry, RNG and guarded-state fixtures. Actual ownership and collision
allocation/removal run; expected state independently tracks the four scatter
iterations, callback-time changes and settled/contact state transitions. Optional
replay consumes the existing private `jp-caltrop-oracle.jsonl`, comparing all 1,000
four-item launch results, final seeds and subsequent control states/cues with
actual MCD terrain/motion instructions. All variants compare full relevant owned
buffers and ABI as well. World attachments, projection/final drawing, water
submission and audio are bounded inputs/observations. These are instruction
records, not ordinary-play sessions; private records and assets remain outside Git.


## Mine placement and blast lifetime (2026-11-16)

`src/game.exe/item_mine.c` recovers PlaceActorMine `800560b0`/512 and ControlMine
`800562b0`/580. The private JP `jp-controllers/c/800560b0.c` and
`jp-items/800562b0.c` exports and PC scalar
`crates/tenchu-core/src/tenchu2/items/mine.rs` at revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied behavior/analysis context.
Retail instructions, actor use and handler-table entry four establish the final
names, layout, refund arithmetic, collision conditions and lifetime. No T1 body
or PC architecture was imported. Both bodies match the normal compiler profile.

`tools/check_item_mine.py` reuses existing item/collision, SDK trigonometry,
alert-state and guarded-buffer fixtures. Expected placement and control independently
model ownership, signed/wrapped arithmetic, trigger flags and callback reloads,
including continued execution after water removal. Actual pool, collision,
iterator, alert and SDK instructions run on retail, rebuilt and independently
linked C. Terrain and world points are supplied; explosion/drawing/audio are
observed boundaries. Complete relevant buffers, guards, calls and ABI agree.
No ordinary-play or visual claim is made; no private/generated game data is added.


## Colored-rice placement, reservation and collection (2026-11-16)

`src/game.exe/item_colored_rice.c` recovers PlaceActorColoredRice
`80055528`/596 and ControlColoredRice `8005577c`/624. Private JP
`jp-controllers/c/80055528.c` and `jp-items/8005577c.c`, the existing
`marker-oracle.py` and PC scalar `crates/tenchu-core/src/tenchu2/items/marker.rs`
at revision `e365f77e930781c51f749a3562a01f98195d7203` supplied analysis and
behavior references. Retail bodies and item/handler use sites establish the
reservation scans, field layout, model-table alias and owner/status collection
order. Both complete bodies match normal C; no T1 body or PC architecture was
imported. Names are descriptive, not debug symbols.

`tools/check_colored_rice.py` extends mine placement, blade SDK/collision,
pickup notification/selection and item-pool fixtures. Expected state independently
tracks reservations, ownership, terrain outcomes and callback-time changes.
Optional replay consumes all 1,200 existing `jp-marker-oracle.jsonl` records,
loading user MCD resources through the established volume/relocation helpers.
Actual terrain, item/collision ownership, notification queue, selection refresh
and SDK arithmetic execute. World points and final graphics/action/selection/
audio remain boundaries. Recorded construction/update results, complete guarded
state, calls and ABI agree on retail, rebuilt and independently linked C. No
ordinary-play or rendered-marker claim is made; assets and captures stay private.


## Grenade construction, full controller draft and explosive replay (2026-11-16)

`src/game.exe/grenade_launch.c` recovers ThrowActorGrenade `80055a8c`/772.
`nonmatching/game.exe/grenade_control.c` reconstructs ControlGrenade
`80055d90`/800 with one unresolved bounce gravity instruction-scheduling region;
it replaces no retail text. Private JP `jp-controllers/c/80055a8c.c`,
`jp-items/80055d90.c`, existing `explosive-oracle.py` and PC scalar
`crates/tenchu-core/src/tenchu2/items/grenade.rs` at revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied analysis/behavior references.
Retail instructions and item-use/handler callers establish the geometry, branch
order, RNG decisions, collision semantics and lifetime. No T1 function body or
PC architecture was imported. Names are descriptive, not debug symbols.

`tools/check_explosives.py` extends mine, blade/caltrop, SDK normalization, RNG,
item/collision and alert fixtures. Owned checks independently model wrapped launch,
bounce, fuse, repeated contact explosions, dud and blast states, including partial
allocation on SDK traps. Optional replay consumes the 1,005 grenade and 1,007 mine
rows in the existing `jp-explosive-oracle.jsonl`; smoke rows await their controller.
The established volume/MCD loaders provide actual user terrain for construction
and motion. Complete owned buffers/callback order/ABI supplement recorded geometry,
state, cues, collision ownership and RNG. Actual item/collision pools, iterator,
alert and SDK instructions run; world points and final effects/rendering/audio
are bounded. Fuse submission retains the old oracle's four RNG draws, rather
than pretending its particle callback was fully executed. These are instruction
records, not ordinary-play recordings; no copyrighted/generated inputs are added.


## Smoke-bomb placement, wall throw and complete controller draft (2026-11-16)

`src/game.exe/smoke_bomb_launch.c` recovers ThrowActorSmokeBomb
`80057444`/1068. `nonmatching/game.exe/smoke_bomb_control.c` reconstructs
ControlSmokeBomb `80057870`/656 with one remaining bounce gravity scheduling
region; it replaces no retail text. Private JP `jp-controllers/c/80057444.c`,
`jp-items/80057870.c`, the existing `explosive-oracle.py` and PC scalar
`crates/tenchu-core/src/tenchu2/items/smoke.rs` at revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied analysis/behavior references.
Retail instructions establish the terrain failure handling, owner/yaw caching,
explicit wall-path flags, emission ages and unsigned-short collision-size loads.
T1 `src/main.exe/ITEM.C`'s ProcItemSmoke/ReqItemSmoke at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed; their fuse, particle
and actor-search architecture differs, so no body was imported.

`tools/check_smoke_bombs.py` extends the existing explosive instruction machine,
owned-state expectations, SDK traps and record replay. The shared replay now
accepts the 925 smoke rows from `jp-explosive-oracle.jsonl`; grenade/mine checks
remain enabled in their existing entry point. User MCD resources drive real terrain
and motion; complete relevant buffers, callback order and ABI agree along with
recorded geometry, flight state, age, cues, collision size/ownership and RNG.
Owned cases supply terrain replies and motion outcomes, including callback
mutations and complete 80-tick emission lifetimes. World transforms and final
smoke/drawing/audio are bounded, matching the existing oracle's effect boundary.
No ordinary-play or visual claim is made; excluded old oracle inputs, private
records and copyrighted assets are not committed or counted as new captures.


## Complete poisoned-rice placement, target search and control (2026-11-16)

`src/game.exe/poisoned_rice.c` recovers ThrowActorPoisonedRice `80057b00`/828,
FindRiceTarget `80057e3c`/424 and ControlPoisonedRice `80057fe4`/1032. Private JP
`jp-controllers/c/80057b00.c`, `80057e3c.c` and `jp-items/80057fe4.c`, existing
`rice-oracle.py` and PC scalar `crates/tenchu-core/src/tenchu2/items/rice.rs` at
revision `e365f77e930781c51f749a3562a01f98195d7203` supplied analysis/behavior
references. Retail instructions, handler five and actor use sites establish the
fields, controller boundary, target search and map-specific contact reaction.
All three complete bodies match the normal compiler profile. ItemObject offset
0x7c is the bait target pointer. The independent 800583ec return stub is not
included or renamed. Names are descriptive, not recovered debug symbols.

T1 `src/main.exe/ITEM.C`'s ProcItemDokudango and target-restoration helpers at
revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed. They use a
rolling/search/eating/poison state machine, stored original-thinking callbacks
and different distance/timing logic; no T1 body or PC architecture was imported.

`tools/check_poisoned_rice.py` extends existing item/explosive, pickup, SDK math,
model-coordinate, collision and guarded-buffer fixtures. Expected state models
full placement/control and nearest selection, including call-time changes, signed
edges, normalization traps and a complete settling/owner-collection sequence.
Optional replay consumes all 1,500 `jp-rice-oracle.jsonl` and 1,000
`jp-rice-target-oracle.jsonl` records using established volume/MCD loaders. Actual
terrain, motion, ray traversal, SDK rotation/normalization and item/collision
ownership run; full state/ABI/call-order comparisons supplement the captured
states, target choices, cues and collision ownership. Bait/action callbacks,
world attachments and final presentation retain explicit fixture boundaries;
notifications and selection refresh execute with selection itself bounded.
This is instruction evidence, not ordinary-play capture/replay. No private record,
terrain, disc content or generated analysis is committed.


## Sleeping-bomb launch, controller draft and JP replay (2026-11-16)

`src/game.exe/sleeping_bomb_launch.c` recovers ThrowActorSleepingBomb
`80059c3c`/772. `nonmatching/game.exe/sleeping_bomb_control.c` reconstructs
ControlSleepingBomb `80059f40`/712, retaining the same unresolved three-instruction
bounce gravity scheduling difference as grenade/smoke control. The controller
replaces no retail text. Private JP `jp-controllers/c/80059c3c.c`,
`jp-items/80059f40.c`, `sleep-bomb-oracle.py` and PC scalar
`crates/tenchu-core/src/tenchu2/items/sleep_bomb.rs` at revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied analysis/behavior references.
Retail instructions, item-use callers and handler-table slot fourteen establish
launch geometry, gravity, collision classes, contact stopping, gas phases and
lifetime. T1 `src/main.exe/ITEM.C` MoveKorogari and ProcItemNemuri at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed: their rolling arithmetic
and sleep-projectile state machine differ, so no function body was imported.
Names are descriptive recoveries, not T2 debug symbols.

`tools/check_sleeping_bombs.py` reuses the explosive, SDK, item/collision and
terrain fixtures, parameterizing only verified shared launch differences. Owned
cases independently model bouncing, contact stopping, gas/collision growth and
expiration, including callback mutations, signed arithmetic and SDK traps. All
1,600 existing `jp-sleep-bomb-oracle.jsonl` records replay with actual user MCD
terrain and ballistic motion using the existing volume loader. Recorded launch/
update state, gas cues, collision flags/size and removal match retail, rebuilt
and independently linked C, together with full guarded state, callback order,
resource immutability and ABI. Item/collision ownership and SDK normalization
execute; world attachments, final gas submission, graphics and audio remain
explicit boundaries. This is instruction evidence, not ordinary play or rendered
gas validation. Private resources and recordings remain outside Git.


## Poison-dart launch, full controller draft and JP replay (2026-11-16)

`src/game.exe/poison_dart_launch.c` recovers FireActorPoisonDart `800566ec`/428.
`nonmatching/game.exe/poison_dart_control.c` reconstructs ControlPoisonDart
`80056898`/632; its only remaining difference is retail's additional eight-byte
frame interval, also present in shuriken/kunai control. It replaces no retail text.
Private `jp-controllers/c/800566ec.c`, `jp-items/80056898.c`, `dart-oracle.py`
and PC scalar `crates/tenchu-core/src/tenchu2/items/dart.rs` at revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied analysis/behavior references.
Retail instructions, item-use callers and handler slot ten establish constructor
stores, 700-unit distance accumulation, projection gates, cleanup differences
and collision ownership. T1 ITEM.C projectile paths were reviewed but no body
was imported; names are descriptive, not recovered T2 debug symbols.

`tools/check_poison_darts.py` combines existing blade launch/flight observers and
item/effect/collision/SDK fixtures. The expectation independently tracks launch,
range, projection samples, real trail-ring updates and cleanup. Actual item/effect
allocation, recycling, collision iteration and SDK normalization execute. Optional
replay consumes all 1,524 retained `jp-dart-oracle.jsonl` rows with user MCD terrain
and real ballistic motion, supplementing captured states/cues with full guarded
state, callback order, resource immutability and ABI checks. The source generator
excluded 76 undefined-read inputs; they are not claimed as recordings. World
attachments and projection/presentation are supplied boundaries, not ordinary-
play or rendered-trail proof. Private records, terrain and outputs stay untracked.


## Complete fire-arrow launch/control and ranged-record replay (2026-11-16)

`src/game.exe/fire_arrow_launch.c` recovers FireActorFireArrow `80056b10`/1264;
`fire_arrow_control.c` recovers ControlFireArrow `80057000`/1092. Private JP
`jp-controllers/c/80056b10.c`, `jp-items/80057000.c`, `ranged-oracle.py` and PC
scalar `crates/tenchu-core/src/tenchu2/items/arrow.rs` at revision
`e365f77e930781c51f749a3562a01f98195d7203` supplied analysis/behavior references.
Retail instructions, handler slot seven, the existing aim/distance functions and
shared flame-sprite data establish targeting, ballistic arithmetic, orientation,
render submission and collision lifetimes. T1 `src/main.exe/ITEM.C` ProcItemArrow
at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed as a projectile reference; its
embedding/controller architecture differs and no function body was imported.
Names are descriptive, not T2 debug symbols. The previous named FindAimTarget
implementation now also has an explicit linker alias for independent fixtures.

`tools/check_fire_arrows.py` reuses explosive/smoke, blade, SDK, terrain, item/
collision and alert fixtures. Owned cases independently model wrapped arithmetic,
player/guard compensation, backward bases, model updates, sprite fields, contact
explosions and lifetime, including aliases/callback changes and SDK/division traps.
Actual model rotation, collision removal/iteration, item ownership and alert
publication execute; world points, aim result, projection and final effects/
graphics/audio remain bounded. The square-root/distance/normalization SDK paths
run, and the separate existing actor-query fixture covers aim selection itself.

Optional replay consumes all 505 Fire and 538 FirePlayer rows from the existing
2,600-row `jp-ranged-oracle.jsonl`, using user MCD terrain and actual ballistic
motion. Captured comparison retains the generator's no-op model update and its
collision-removal stub, which sets the disabled flag while retaining the index.
Record 61 exposes the resulting extra post-removal contact explosion. A separate
pass over the same recorded inputs executes real model updates/removal and checks
retail/rebuilt/independent-C full guarded state and callback order. This distinction
is explicit; no capture was altered. Recorded launch RNG, state, cues, collision
geometry/ownership and removal supplement ABI and terrain-immutability checks.
These are instruction checks, not ordinary play or rendered flame validation.
Private captures/assets and generated analysis remain outside Git.

The PC reference HEAD was rechecked at `63c82b53e5b250de947b6e508a29a3a32eecbe29`;
its dart, sleeping-bomb and arrow source files are unchanged from the cited
`e365f77e930781c51f749a3562a01f98195d7203`. Sibling worktrees remain read-only.


## Ordinary-arrow construction, embedding and lifetime (2026-11-16)

`src/game.exe/arrow_launch.c`, `arrow_control.c` and `arrow_embedded.c` recover
SpawnArrow `8005c304`/852, ControlArrow `8005c658`/1020 and
ControlEmbeddedArrow `8005ca54`/88. Private JP `jp-controllers/c/8005c304.c`,
`8005c658.c`, `8005ca54.c`, the item exports, `ranged-oracle.py` and PC scalar
`crates/tenchu-core/src/tenchu2/items/arrow.rs` at revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied analysis/behavior references.
Retail instructions, item-use callers and handler slots 16/17 establish the
ownerless constructor, mutable distance, cached-bone embedding and postincrement
lifetime. T1 `src/main.exe/ITEM.C` ProcItemArrow/ReqItemArrow at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed; T2's structures and controller
flow differ and no function body was imported. Names are descriptive, not symbols.
The existing SDK ABI declarations now include TransposeMatrix and GsMulCoord2,
whose retail entry points and callers were reviewed directly.

`tools/check_arrows.py` reuses the fire-arrow, explosive, blade, item/collision,
terrain and SDK fixtures. It independently models compensation/RNG, basis
columns, contact priority, cached-parent rotation, wrapped clamp arithmetic and
complete embedded lifetimes. Real SDK transpose/composition, item ownership and
collision iteration/removal execute. The existing bounded COP2 implementation is
extended for the two IR-vector MVMVA forms in the SDK long-vector rotation helper.
Independent saturated matrix arithmetic checks the composed rotation and padding.
Uninitialized inverse-translation words are intentionally excluded from boundary
observations because the controller overwrites all composed translation words;
distinct stale stack patterns verify that they do not escape into owned state.
No stale translation value is normalized or patched in the running game code.

All 1,013 Arrow rows from `jp-ranged-oracle.jsonl` replay with user MCD terrain and
actual ballistic motion. Recorded launch/update state, RNG, cues, collision flags/
geometry/ownership and removal are supplemented by full guarded state, ordered
callbacks, ABI and immutable-resource checks. Captured disable retains the
recorder's collision index; a separate pass uses the actual disable helper.
Owned cases extend this to multiple contacts, clamp overflow, sentinel mutation,
input aliases, complete lifetimes and oldest-item recycling. The shared recorded
cue converter now preserves impact position/direction. Drawing, sound and final
impact emission remain boundaries, not ordinary-play or rendered-output evidence.
Private records/assets and generated analysis stay outside Git; sibling trees
remain read-only.


## Gun launch traces and delayed contact resolution (2026-11-16)

`src/game.exe/gun_launch.c` and `gun_control.c` recover FireActorGun
`8005d1d4`/684 and ControlGun `8005d480`/364. Private JP
`jp-controllers/c/8005d1d4.c`, `8005d480.c`, item/game exports,
`ranged-oracle.py` and PC scalar `crates/tenchu-core/src/tenchu2/items/gun.rs`
at revision `63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied analysis/behavior
references. Retail instructions and actor attack callers establish the cached
muzzle, target-dependent terrain traces, immediate endpoint placement and delayed
collision lifetime. T1 `src/main.exe/ITEM.C` ProcItemGun/ReqItemGun at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed; its phased firing architecture
differs and no body was imported. Names remain descriptive, not debug symbols.

`tools/check_guns.py` reuses fire-arrow/explosive, item/collision, SDK, terrain and
alert fixtures. Owned expectations independently model targeting/range arithmetic,
hit/source aliases, endpoint shifts, age overflow, contact-counter/mask disagreement,
impact direction, callback ordering and unconditional cause-one alert publication.
The shared fire-arrow expectation now supports that existing half-duration cause.
Actual SDK math, item ownership/recycling, collision iteration/removal and alert
publication execute. Owned trace/terrain replies, world attachment and presentation
remain explicit boundaries.

All 544 Gun rows from `jp-ranged-oracle.jsonl` pass with user MCD terrain, actual
TraverseTerrainRay/TraceItemAim and height queries. Captured state, RNG, cues,
collision and removal supplement full guarded state, ordered callbacks, ABI and
resource immutability across retail, rebuilt and independent C. The fixture uses
the original recorder's two-million-instruction cap for long traversals, while
requiring actual return/ABI restoration. The recorder stubs collision disable;
this controller's terminal cleanup permits its captured fields to match with the
real disable helper, which executes in every gun check. The three ranged fixtures
now consume all 2,600 retained records; none are ordinary-play or rendered-output
proof. Private records/assets and generated analysis stay untracked, and sibling
repositories remain read-only.


## Invisibility activation, projected trail and concealment lifetime (2026-11-16)

`src/game.exe/invisibility_launch.c` and `invisibility_control.c` recover
UseActorInvisibility `800583f4`/188 and ControlInvisibility `800584b0`/1128.
Private JP `jp-controllers/c/800583f4.c`, `800584b0.c`, the item/game exports,
`invisibility-oracle.py` and PC scalar `crates/tenchu-core/src/tenchu2/items/invisibility.rs`
at revision `63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied analysis and captured
behavior references. The scalar reference covers age/mode/face transitions; the
retail instructions additionally establish projected geometry, actual trail
ownership, callback resampling and invalid early null-trail reads. T1
`src/main.exe/ITEM.C` at revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` was
consulted; no function body was imported. Names are descriptive, not debug symbols.

The full-word global at `8008e974` is now ConcealmentMode throughout existing
actor C and drafts. The constructor writes one, the age-60 branch writes two,
and cleanup clears it; existing actor/AI consumers corroborate concealment use.
Other values remain accepted exactly as before. ItemObject.target now names its
actor/model alternatives without changing layout; invisibility stores a model,
while arrows, guns and poisoned rice retain their actor member.

`tools/check_invisibility.py` reuses dart/blade, item/effect ownership and trail
fixtures. Actual pool allocation/recycling and trail ring instructions execute.
Owned expectations independently model mode gates, wrapped ages, face masks,
geometry narrowing, callback ordering, complete lifetimes and repeated activation.
World transforms/points, projection and final quad submission remain boundaries.
The saved `jp-invisibility-oracle.jsonl` contributes all 1,200 existing records.
A captured pass preserves the recorder's no-op trail helper and projection
without output writes, checking its saved states. A separate real-trail pass
compares full guarded state and ordered callbacks across retail, rebuilt and
independent C: 861 return; 339 reach the actual null+0xc6 read. The latter compare
partial state/fault location and make no return/ABI claim. Normal returns also
check ABI preservation. The source retains post-removal rendering/reactivation
and unconditional early trail appends rather than repairing original behavior.
These are instruction fixtures, not ordinary-play or rendered-output evidence.
Private captures/assets and generated analysis remain outside Git; sibling
repositories remain read-only.


## Confusion-powder placement and collision lifetime (2026-11-16)

`src/game.exe/confusion_powder.c` recovers UseActorConfusionPowder
`80058918`/376 and ControlConfusionPowder `80058a90`/80. Private JP
`jp-controllers/c/80058918.c`, `80058a90.c`, the item/game exports,
`powder-oracle.py` and PC scalar `crates/tenchu-core/src/tenchu2/items/powder.rs`
at revision `63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied analysis and behavior
references. Retail instructions, the actor's item-14 caller and handler slot 11
establish cached bone-two placement, collision attributes and old-age lifetime.
T1 `src/main.exe/ITEM.C` and ReqItemUse at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed as item-system references;
no body was imported. The names are descriptive, not T2 debug symbols.

`tools/check_confusion_powder.py` reuses mine, blade, item/collision, terrain and
SDK fixtures. Owned expectations cover height-before-offset ordering, retained
missing terrain, signed shifts/wrap, cached world-point emission, resampled yaw,
callback changes, expiry and oldest-item recycling. Actual allocation/removal
and trigonometry execute. All 1,000 rows of `jp-powder-oracle.jsonl` replay with
actual terrain and the user's MCD data. Captured state, emission cues, collider
flags/dimensions/owner and removal supplement full guarded state, ordered
callbacks, ABI and terrain immutability across retail, rebuilt and independently
linked C. The original capture stubs collision helpers; its saved fields match
with the real helpers in this fixture. Attachment and final SpawnConfusionPowder
emission are boundaries; the latter has separate recovered-C particle checks.
No ordinary-play, guard-response or rendered-output claim is made. Private
records/assets and generated analysis remain outside Git; sibling trees remain
read-only.


## Teleport activation, target selection and delayed relocation (2026-11-16)

`src/game.exe/teleport_launch.c`, `teleport_target.c` and `teleport_control.c`
recover UseActorTeleport `800594dc`/276, FindTeleportTarget `800595f0`/468
and ControlTeleport `800597c4`/368. Private JP `jp-controllers/c/800594dc.c`,
`800595f0.c`, `800597c4.c`, item/game exports, `teleport-oracle.py` and PC scalar
`crates/tenchu-core/src/tenchu2/items/teleport.rs` at revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied analysis and behavior references.
Retail instructions establish the foot-point field, full-width camera store,
reloaded pointers, equality-only timing and exact signed/wrapped arithmetic.
T1 `src/main.exe/ITEM.C` ProcItemTeleport/ReqItemUse at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed. Its camera-aim teleport
flow differs from T2's delayed actor-relative move; no body was imported.
Names remain descriptive, not T2 debug symbols.

`tools/check_teleport.py` reuses powder/mine, item ownership, actor-query, terrain
and SDK fixtures. Owned expectations cover eligibility, nearest/tie selection,
full squared-distance wrap, signed absolute bounds, resampled actor tables/counts,
constructor callback ordering, sequential aliased writes, target-relative placement
and complete lifetimes. Real item allocation/recycling/removal, target selection,
SDK square root and trigonometry execute; final paper emission and world points
remain boundaries. Constructor Y comes from the first foot point, not its floor
probe, and effects address PlayerActor rather than necessarily the owner.

All 1,600 rows of `jp-teleport-target-oracle.jsonl` and all 600 rows of
`jp-teleport-update-oracle.jsonl` replay. Updates execute real terrain with the
user's MCD resources. Captured targets, positions, yaw, age, camera and removal
supplement full guarded state/callbacks, ABI and immutable terrain checks across
retail, rebuilt and independent C. Actual item removal replaces the recorder's
stub while retaining the saved outcomes. Paper construction has separate existing
particle checks; these tests do not claim ordinary play or rendered teleport
accuracy. Private records/assets and generated analysis stay outside Git, and
sibling repositories remain read-only.


## Fire-breath waves and expanding child blasts (2026-11-16)

`src/game.exe/fire_breath.c` and `fire_blast.c` recover UseActorFireBreath
`80059934`/256, ControlFireBreath `80059a34`/520, SpawnFireBlast
`800564f4`/324 and ControlFireBlast `80056638`/180. Private JP
`jp-controllers/c/80059934.c`, `80059a34.c`, `800564f4.c`, `80056638.c`,
item/game exports, `fire-breath-oracle.py` and PC scalar
`crates/tenchu-core/src/tenchu2/items/fire.rs` at revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied analysis and behavior references.
Retail instructions establish the constructor's payload return, cached phase,
resampled yaw/owner, untouched vector word, cause-two alert and exact collision
lifetime. T1 `src/main.exe/ITEM.C` ProcItemKaengeki/ReqItemKaengeki at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed; its phased animation/item
architecture differs and no body was imported. Names are descriptive, not symbols.

`tools/check_fire_breath.py` reuses powder/mine, item/collision, terrain, fire-arrow
alert and SDK fixtures. The existing alert expectation now accepts a child-position
argument with unchanged default behavior. Owned checks execute actual child-item
construction, allocation/recycling/removal, collision setup/disable and alert
publication. They vary signed arithmetic, stale vector-word contents, aliases,
callbacks, complete lifetimes and full-pool self-recycling. The list schedule
follows the recovered UpdateItems next-link behavior, including children appended
during a tick, while excluding that dispatcher's unrelated exploration/drawing
work. It does not claim to execute a whole gameplay update.

All 600 `jp-fire-breath-oracle.jsonl` and 120 `jp-fire-blast-oracle.jsonl` rows
replay. Terrain placement uses actual user MCD data. Captured breath comparison
retains the old recorder's stubbed child constructor; a separate pass runs actual
child construction from identical inputs and compares full guarded state and
ordered callbacks across retail, rebuilt and independent C. Captured parent state,
blast positions, sound, collision properties and expiry supplement ABI and terrain
immutability checks. The unrecorded fourth stack word is seeded consistently and
varied in owned checks; no game initialization is added. World attachment and
final explosion emission remain boundaries, with separate existing effect checks.
These fixtures do not establish ordinary play or rendered fire. Private assets,
records and generated analysis remain outside Git; sibling trees stay read-only.


## Spit, smoke-trap and poison status clouds (2026-11-16)

`src/game.exe/status_cloud.c` recovers SpawnSmokeTrap `8005ce94`/68,
SpawnPoisonCloud `8005ced8`/68, SpawnSpitProjectile `8005cf1c`/340 and
ControlStatusCloud `8005d070`/356. Private JP `jp-controllers/c/8005ce94.c`,
`8005cf1c.c`, `8005d070.c`, `80046630.c`, `cloud-oracle.py`, `objects-oracle.py`
and PC scalar `crates/tenchu-core/src/tenchu2/items/cloud.rs` at revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied analysis/behavior references.
The extra poison wrapper has no private Ghidra export; retail instructions and
its provisional spim span establish its 68-byte boundary. Its flag 0x501c selects
the poison branch in recovered actor damage. No direct caller or data-pointer
reference appears in the current GAME.EXE inventory, so actual use is unresolved.
The smoke wrapper is called by the map-object path at `8005e66c`; actor spit calls
the shared constructor and assigns the collider owner. Retail instructions verify
full vector copies, payload return, signed age behavior and post-effect resampling.
T1 `src/main.exe/ITEM.C` ProcItemSmoke at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed; its moving bomb/fuse and
actor-search flow differs. No body was imported. All new names are descriptive.

`tools/check_status_cloud.py` reuses item-pool/collision ownership and guarded
instruction fixtures. Owned cases cover all three variants, aliased sources,
fourth-word preservation, signed age wrap, post-callback age/index changes,
complete 81-update lifetimes and oldest-item recycling. All 24 private
`jp-cloud-oracle.jsonl` records replay their full 1,944 updates with real item and
collision helpers, replacing the recorder's stubs while matching its saved fields.
Full guarded state, ordered callbacks and ABI compare retail, rebuilt and
independently linked C. The final dispersing-smoke emission is bounded, with
separate existing recovered particle checks. No ordinary-play or rendered-output
claim is made. Private records/assets and generated analysis remain outside Git;
sibling repositories remain read-only.


## Returning spear-trap construction and lifetime (2026-11-16)

`src/game.exe/spear_trap.c` recovers SpawnSpearTrap `8005caf0`/592 and
ControlSpearTrap `8005cd40`/340. Private JP `jp-controllers/c/8005caf0.c`,
`8005cd40.c`, `trap-oracle.py`, `projectile-oracle.py`, `objects-oracle.py` and PC
scalar `crates/tenchu-core/src/tenchu2/items/trap.rs` at revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied analysis/behavior references.
The object recorder identifies the spawn as Spear. Retail instructions establish
its exact extent, payload return, basis arithmetic, movement timing and continued
post-removal drawing/contact checks. The existing recovered T2 `arrow_launch.c`
provided the shared normalization/cross-product structure; changed stores, state,
owner and flags were separately verified. T1 `src/main.exe/ITEM.C`
ProcItemArrow/ReqItemArrow at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed as projectile references;
their flight/target architecture differs and no body was imported. Names are
descriptive rather than T2 debug symbols.

`tools/check_spear_traps.py` reuses arrow/explosive, item/collision, SDK and terrain
fixtures. It executes real pool allocation/recycling/removal, collision ownership,
contact iteration and normalization, including three matching SDK traps. Owned
checks cover aliases, full vector words, vertical/overflow directions, age wrap,
ignored motion results, callback changes and complete extension/retraction/expiry.
All 300 `jp-trap-oracle.jsonl` records replay with actual user MCD terrain and
ballistic motion. Captured launch/update state, transform, dimensions, sounds and
removal supplement complete guarded state, ordered callbacks, ABI and immutable
terrain comparisons across retail, rebuilt and independently linked C.

The capture-compatible pass retains the recorder's disabled collider index. The
actual-helper pass clears it, as retail does. Nine records that expire with a body
contact therefore lose only the recorder's extra post-removal sound 50; the exact
conditions and cue difference are asserted. Three additional complete 40-update
lifetimes run with actual terrain from saved launch inputs. Final drawing/sound
are boundaries, so no ordinary-play or rendered-output claim follows. Private
records/assets and generated analysis stay outside Git; reference trees remain
read-only.


## Explicit-reference resurrection voice playback (2026-11-16)

`src/game.exe/actor_audio_relative.c` recovers PlayActorVoiceRelativeTo
`8005d5ec`/76 and PlayActorSoundRelativeTo `8005d638`/340. Private JP
`jp-controllers/c/8005d5ec.c`, `8005d638.c`, `8005a5f0.c` and
`resurrection-oracle.py` at PC revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` establish the explicit-reference
arguments and resurrection callers. The existing recovered `actor_audio.c`
provides the common voice-bank/spatial shape; retail instructions verify the
changed reference origin and omitted per-axis bounds. PC `tenchu2/audio.rs`
provides the ordinary listener/playback reference, not this helper's unbounded
input policy. T1 `src/main.exe/SEMNG.C` SoundEx and `AUDIO.C` PlaySE at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed; distance/pan policy
and backend differ and no body was imported. New names are descriptive.

`tools/check_relative_audio.py` reuses the audio/SPU, SDK and guarded instruction
fixtures. Real math and sound dispatch run; final SPU hardware calls are bounded.
Owned cases cover all arguments, pointer bypasses, distinct reference/camera,
wrapped squared arithmetic, bank truncation, callback resampling and both known
INT_MIN ratan2 traps. Guarded state, ordered calls and ABI compare retail, rebuilt
and independent C. The 8,000-operation `jp-audio-oracle.jsonl` sequence also passes
with 1,392 equivalent spatial operations adapted to the explicit-reference entry.
The shared replay snapshot check now includes all supplied machines. This adapted
sequence preserves recorded sound/state outcomes but is not a recording of this
entry or the resurrection sequence; the latter is subsequent work. No audible
output or ordinary-play claim is made. Private records/assets and generated
analysis remain outside Git, and sibling repositories remain read-only.


## Resurrection marker selection, decoy and return phases (2026-11-16)

`src/game.exe/resurrection.c` recovers ResurrectActor `8005a21c`/980 and
ControlResurrection `8005a5f0`/1020. Private JP `jp-controllers/c/8005a21c.c`,
`8005a5f0.c`, `resurrection-oracle.py` and PC scalar
`crates/tenchu-core/src/tenchu2/items/resurrection.rs` at revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied analysis/behavior references.
Retail instructions establish the returned payload, marker arithmetic and ties,
sequential alias-sensitive copies, signed health/fade rules, cached/resampled
values, streaming gates and continued draw after removal. Private camera helpers
`8005f294.c` and `80061a1c.c` establish the CameraSnap flag's smoothing bypass;
full camera recovery remains separate. Existing T2 model/face, actor, item and
map-streaming layouts are reused. T1 `src/main.exe/ITEM.C`
ProcItemKawarimi/ReqItemKawarimi at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed; their particle-decoy
flow differs, and no body was imported. Names are descriptive, not T2 symbols.

`tools/check_resurrection.py` reuses arrow/item ownership, SDK/model rotation,
concealment face layouts, terrain and guarded instruction fixtures. Owned checks
cover nearest-marker selection, missing markers, full position copies, aliases,
health and arithmetic extremes, short roll/fade arithmetic, clock wrap, signed
face counts, callback changes, complete ready/delayed return phases and pool
recycling. Real allocation/removal, RNG and model coordinate updates execute.
The constructor's provisional return type is corrected to its observed payload
pointer; already recovered actor-damage callers continue to match exactly.

All 1,000 `jp-resurrection-oracle.jsonl` rows replay their 18,857 sequential
updates, including 105 voice events, with actual user MCD terrain. Saved decoy
transforms, actor health/flags/positions, return state, RNG, fades, voices, smoke
and expiry supplement complete guarded state/callbacks, ABI and immutable terrain
comparisons across retail, rebuilt and independent C. Actual item removal retains
the recorded outcomes. Model drawing, screen fades, action changes and final
voice/smoke emission are bounded consistently with the existing recorder; separate
helper checks do not turn this into ordinary-play or rendered-output proof.
Private records/assets and generated analysis remain outside Git; all reference
repositories stay read-only.


## Terrain-trigger activation and projectile handoff (2026-11-16)

`terrain_effect.c::GetTerrainEffect` is exact at `8005e1b8..8005e858`, with its
88-byte switch table at `80013008`. The private JP export
`jp-controllers/c/8005e1b8.c`, `objects-oracle.py`, saved
`jp-objects-oracle.jsonl`, and PC
`crates/tenchu-core/src/tenchu2/environment/triggers.rs` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` provide analysis/behavior evidence.
Original instructions, table destinations and recovered normal/ready actor callers
were reviewed. Existing T2 map-action/object/probe/actor layouts and the separately
recovered projectile constructors establish the interfaces; no T1 trigger body or
PC architecture was imported. Already verified T1-derived SDK/vector declarations
remain in use through those interfaces.

The short global TerrainEffectsDisabled at `8008e9a0` is named for the observed
gate only; it is distinct from ConcealmentMode and its lifecycle remains open.
Kind 19's dead-camera transition precedes health/visibility/height checks. All
other gates preserve signed counts and wrapped inclusive height bounds. Collapse
activation preserves low state bits; doors and projectiles replace state. Rolling
activation probes before setting state, reads the action-count low byte into the
node material, caches the signed target, then reloads list bases/yaw around trig.
Shift-before-negate scaling and signed actor-height division retain retail results.
Short index/target locals and sampling target before writing activation reproduce
the compiler's original load/conversion schedule without padding or exceptions.

The direction VECTOR's pad remains stale stack data at caller SP-20. Arrow
construction reads and can modify it: INT_MIN selects the fire variant, negative
values alter vertical velocity, and values above 2048 consume RNG for aiming.
Smoke copies all four words; spear construction ignores the fourth. Source code
retains this behavior rather than zeroing the vector. Full angle/position words,
sound-before-shot ordering, resampling after callbacks and cached return kind
are checked explicitly.

`check_terrain_effect.py` reuses the item/arrow/spear/cloud expectations, SDK/GTE
machine, owned-state/ABI helpers and existing object recorder. Its 638 owned cases
and thirty actual-constructor/cooldown/retrigger sequences pass original, rebuilt
and independently linked C. The sequences construct sixty projectiles and execute
the original map-action dispatcher for all 151/301 cooldown updates. Their stack
pad is explicitly seeded for each activation; dispatcher scratch stack is excluded
from persistent state comparisons between the activations. Actual item allocation,
registration, collision and SDK/RNG behavior execute, while sound and terrain
responses are supplied boundaries.

All 5,000 existing surface records pass with saved object/action/node fields,
return codes, background state and ordered sound/shoot events, supplemented by
complete owned-memory guards and ABI comparison. The saved recorder uses terrain
and projectile stubs and stores only XYZ shot direction; those limits are retained
in that pass. Actual projectile integration is separate and verifies all four
vector words. These checks do not prove full mission play, rendered effects or
ordinary-input replay. Game files and recorded private data remain outside Git.


## Camera slope pitch and wall avoidance (2026-11-16)

`camera_terrain.c` recovers GetActorTerrainPitch `8005e858`/304 and
PushCameraFromWalls `8005e988`/1164, with the local table's 64-byte initializer
at `80013060`. Both match under the normal compiler profile. Private JP exports
`jp-controllers/c/{8005e858,8005e988}.c`, `camera-oracle.py`,
`jp-camera-oracle.jsonl`, `camera-view-oracle.py` and
`jp-camera-view-oracle.jsonl`, plus PC
`crates/tenchu-core/src/tenchu2/camera/{geometry.rs,follow.rs}`, `camera.rs`,
`crates/tenchu-assets/src/tenchu2/camera.rs` and
`crates/tenchu-pc/src/tenchu2/tests/source_camera.rs` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supply behavior, layout and recorder
context. The C source was checked against original instructions, table contents,
full extents and camera callers; exports alone are not identity proof.

T1 `src/main.exe/CAMERA.C::{camera_terrain_pitch_,push_from_walls_}` at read-only
revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies algorithm/naming
context. The pitch comparison preserves the common -sine/cosine division by 16,
height-delta gate and +/-341 clamp. T2 queries relative terrain twice instead of
interpolating T1's cached actor node. T1's two radius probes and reflection lookup
are not T2's cardinal/diagonal traversal policy and were not imported. Names here
are descriptive; neither helper has a recovered T2 debug symbol.

T2 samples yaw and position pointers again around calls, resets CurrentNode before
each query and retains the final query state. Wall avoidance snapshots all four
position words and copies its 16-entry short-pair table locally, including the
original compiler's aligned/unaligned copy paths. Four cardinal rays and conditional
four diagonal rays retain their 200-unit directions/count twelve, signed threshold
arithmetic, corner OR rules and live-point comparisons. Mask modulo five is signed
short. The independent corner clearance switches from 600 to 1000 above margin
500. The clearance temporary is reused as the final X coefficient, reproducing
the original short conversions without forced registers or compiler-only padding.

`check_camera_terrain.py` reuses owned-state, ABI, map-loading, scalar math and
private recorder machinery. Its bounded GTE hook is adapted from `camera-oracle.py`
(MVMVA with 44-bit accumulation, SQR, GPF and the observed register transfers),
with scratchpad addressing handled through the existing physical-address helper.
It is not a complete GTE/renderer. Owned cases supply height/traversal replies;
72 pitch and 267 wall cases verify arithmetic edges, cache resets, callback pointer
reloads, all masks, corner thresholds, aliases and full guards on retail, rebuilt
and independently linked C. Runtime instruction fixtures do not establish play.

The same three builds replay all 5,520 existing JP full-camera records with actual
MCD terrain and SDK math, exercising pitch 343 times and wall avoidance 4,214 times.
Eye/look/roll, modes, aiming, histories, smoothing, RNG and terrain cursors match
the saved snapshots. Complete owned state, ordered callbacks, ABI and map
immutability agree across builds. Loaded-image bytes are retained around mutable
inputs so neighboring camera constants are not replaced with guard patterns.
World roots, underwater presentation and final view submission remain the original
recorder's boundaries. The surrounding camera code still executes preserved retail
instructions; only the two recovered helpers count toward source coverage.

All 2,000 existing JP SDK view-matrix records also pass through the adapted GTE
hook on all three builds. Rotation/translation, complete matrix storage, input
preservation and outer guards are checked. These records validate the adapter's
observed operations; they do not add SDK C coverage or establish rendering.


## Camera vector smoothing and mode policy (2026-11-16)

`camera_smoothing.c` recovers SmoothCameraVector `8005f094`/512 and
MakeCameraDifference `8005f294`/676. The names describe verified behavior, not T2
debug symbols. Both match the normal compiler profile with the observed GP-relative
CameraSnap/CameraMode/CameraActor accesses. The new CameraSmoothing layout and
look/eye globals at `80084b0c`/`80084b1c` follow the original loads/stores and retail
initializers; no initializer or alignment padding is counted as recovered C data.

T1 `src/main.exe/CAMERA.C::{MakeDifSub,MakeDif}`, `game_types.h::TMakeDifInfo` and
`main.exe.h`'s view-vector casts at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` provide algorithm/type context. T2
extracts cosine into the already recovered VectorCosineS, retains the snap flag and
adds mode/action-specific smoothing changes. T1 behavior was not substituted for
these differences. T2's full-width length calculation, short movement vector,
wrapped products, signed divisions, cached cap and later live speed/acceleration
reads were checked instruction by instruction. History is written after output;
output uses the untruncated speed while history stores it as short.

PC `crates/tenchu-core/src/tenchu2/camera.rs`,
`crates/tenchu-core/src/camera/smoothing.rs`,
`crates/tenchu-assets/src/tenchu2/camera.rs` and private
`tenchu2-campaign-20261108/jp-controllers/c/{8005f094,8005f294}.c`,
`camera-oracle.py` and `jp-camera-oracle.jsonl` at read-only repository revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` provide prior T2 behavior, layout and
recording context. Private files are local evidence outside that Git revision.
The scalar C follows T2 call/write order and raw short snap comparisons; the PC
camera's owned state and boolean snap abstraction are not copied into the decomp.

`check_camera_smoothing.py` extends the existing camera instruction adapter,
geometry machine, owned memory and ABI checks. It passes 416 real-math vectors,
283 bounded math cases, three overflow traps and 232 mode/alias cases against
retail, rebuilt and independently linked C. Math replies expose callback reloads,
short/full-width arithmetic and exceptional divisions; the negative supplied
lengths do not assert normal gameplay reachability. Partial writes at traps and
complete history/pad/guard state are checked separately from returning ABI.

The same three builds pass all 5,520 existing JP full-camera records with actual
terrain, geometry and SDK math: 1,601 view-difference and 1,756 smoothing calls.
Saved snapshots, full owned memory, call order and immutable terrain agree. This
reuses the previously checked GTE adapter without enlarging its supported scope.
World attachment, underwater presentation and final view submission keep the
recorder's boundaries. No new raw-input framework or ordinary-play claim is made.


## Camera terrain clipping and endpoint transform candidate (2026-11-16)

`camera_clip.c` recovers ClipCameraRay `8005fa54`/1320 with verified GP accesses
to CameraMode and CameraActor. Private JP `jp-controllers/c/8005fa54.c`, original
instructions and the callers `8005ff7c`/`800608f0` establish the ceiling and ray
policies. The private export removes two unreachable compiler division-overflow
blocks; normal scalar C retains them and matches the entire retail extent.

PC `crates/tenchu-core/src/tenchu2/camera/geometry.rs::{endpoints,clip}` and
`crates/tenchu-assets/src/tenchu2/camera.rs` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29`, together with local private
`tenchu2-campaign-20261108/{camera-oracle.py,jp-camera-oracle.jsonl}` and
`jp-controllers/c/{8005f538,8005fa54}.c`, provide prior behavior/layout evidence.
Private files are local evidence outside the Git revision. T1
`src/main.exe/CAMERA.C::MakeCameraPosition` and its critical-hit camera path at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` provide transform-pipeline context;
T2's target origins, ceiling conditions and manual terrain ray are kept as observed.

Clipping preserves the actor-position snapshot, duplicate floor query, live
mode/material/sequence/node reads, raw-node height thresholds, signed-short ray
steps, mode-15 Y exception and all-four-word output copies. Zero lengths become
one; short shift/narrowing, divide-before-multiply backoff and wrapped fixed-point
ratio arithmetic retain source behavior. The scan-limit variable is reused for
the final fraction, reproducing the retail signed branch and result register.

`check_camera_clip.py` reuses the established camera machine, scalar geometry,
owned-memory guards, ABI checks and private replay. Its 790 cases cover ceiling
limits and thresholds, every ray miss point, no hit, truncation/overflow, aliases,
callback mutations and supplied length boundaries. The trapped final division
checks partial writes without demanding a return epilogue. Negative supplied
lengths expose arithmetic guards without claiming normal gameplay reachability.
All 5,520 saved camera updates pass with real MCD terrain and SDK math, including
2,369 clipping calls. Complete camera/smoothing/RNG/terrain state, owned guards,
call order and map immutability agree across retail, rebuilt and independent C.
World attachment, underwater presentation and view submission retain the original
recorder's boundaries; this is not rendering or ordinary-input validation.

`nonmatching/game.exe/camera_endpoints.c` reconstructs TransformCameraEndpoints
`8005f538`/1308. It uses the original scratchpad addresses, live actor/target fields,
stealth-origin table at `800849bc`, SDK transforms and four point submissions.
Its text size and all non-stack instructions match; 33 stack instructions differ
because the candidate frame is sixteen bytes smaller. No dummy locals, padding or
register pins are introduced, and it contributes no matching C coverage. The
optional fourth replay machine executes the candidate alongside independent
clipping C and passes all 5,520 records (2,508 endpoint calls) with the same guarded
state and call order. That behavior evidence does not resolve the original stack-local layout.


## Stealth camera selection and placement/first-person candidates (2026-11-16)

`camera_stealth.c` recovers SelectStealthCamera `800608f0`/480. Its descriptive
name, StealthCameraPoses declaration and 128/32-byte table strides follow the JP
instructions, private `jp-controllers/c/800608f0.c` and caller `80060ad0`. There
are no T2 debug symbols. The seven-angle search and preferred-character variation
are verified T2 behavior, not transferred T1 symbol identities. The original
table at `8008463c` remains disc-backed data rather than claimed C data recovery.

PC `crates/tenchu-core/src/tenchu2/camera.rs::{stealth,solve}`,
`crates/tenchu-core/src/tenchu2/camera/geometry.rs::first_person` and
`crates/tenchu-assets/src/tenchu2/camera.rs` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` provide prior behavior/layout context.
The scalar C keeps the original signed/unchecked indices, live actor reads and
raw short flags rather than substituting the PC implementation's safe indexing
and owned actor snapshots. Local private
`tenchu2-campaign-20261108/jp-controllers/c/{8005ff7c,80060314,800608f0,80060ad0}.c`,
`camera-oracle.py` and `jp-camera-oracle.jsonl` provide analysis and recorded
instruction evidence outside that Git revision.

T1 `src/main.exe/CAMERA.C::{MakeCameraPosition,CameraDirection,CameraType1}` at
read-only revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related
view-local, transform, smoothing and critical-camera context. T2's preferred
selection, ceiling probes, short input clamps, action-specific heights, fixed-point
shifts and three-sample filtering remain as observed in its own executable.

`check_camera_stealth.py` adapts the existing camera/GTE and owned-memory/ABI
fixtures. It checks 832 selection cases using real SDK RNG with supplied endpoint,
clip and placement boundaries, including both RNG coin outcomes, all seven start
rows, search exhaustion, fraction thresholds and callback mutations. Original,
rebuilt and independently linked selection C also pass all 5,520 saved JP camera
updates with actual terrain/SDK math, including 139 selections. Initial stack
bytes are identical across builds and subsequent stack writes persist. Full guarded
state/callbacks and immutable MCD data agree; world/underwater/view boundaries
retain the existing recorder's scope, without an ordinary-play or rendering claim.

`nonmatching/game.exe/camera_first_person.c` reconstructs
MakeFirstPersonCameraDifference `80060314`/1500. The local GsRVIEW2 target is
confirmed by six original stack stores, including the ones omitted from the private
export's simplified expressions. All non-stack instructions match; 71 stack
instructions differ because its frame is sixteen bytes smaller. This candidate
alone passes strict full-camera integration on all 5,520 records, with 2,782 calls.
Its unexplained extent remains open; it is not registered in matching units.

`nonmatching/game.exe/camera_placement.c` reconstructs SolveCameraPlacement
`8005ff7c`/748. Its eight differences are stack-frame/saved-register instructions;
the original unused sixteen-byte extent precedes the saved registers. Despite
identical non-stack instructions, strict replay fails at record 11 when a later
first-person ray copies a different fourth word from the retained stack into
`800c3024`. At that point the recorded camera fields still agree, but full owned
state/call arguments do not. Mode-15 view copying also includes untouched roll and
parent words. No zeroing, ignored pad comparison or artificial storage is used to
hide either boundary. The `--draft` diagnostics leave the failure visible.


## Camera initialization and complete dispatcher candidate (2026-11-16)

`camera_init.c` recovers InitCamera `80061a1c`/180. Original JP instructions,
the private `jp-controllers/c/80061a1c.c` export and callers establish its null
owner policy and overlapping four-word position copies. The original position
pad becomes look-X before roll is cleared; no assumption that pad is zero is made.
SetModelColorEffect is the existing recovered color-table helper, not a newly
counted function. The descriptive camera modes and state names are inferred from
T2 behavior; no original T2 symbol identity is claimed.

`nonmatching/game.exe/camera_update.c` reconstructs UpdateCamera `80060ad0`/3916
from its original instructions, private export and camera callees. The two local
SVECTOR literals reproduce sixteen small-data bytes at `8008e9a8`. Twenty-one
instructions still differ: fourteen frame/save operations and seven reflection
register choices. The original unexplained sixteen-byte frame extent remains open;
the candidate and data are not registered in matching coverage.

PC `crates/tenchu-core/src/tenchu2/camera.rs::{reset,solve,stealth}`,
`crates/tenchu-core/src/tenchu2/camera/follow.rs`,
`crates/tenchu-core/src/tenchu2/camera/geometry.rs::first_person` and
`crates/tenchu-assets/src/tenchu2/camera.rs` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supply prior behavior/table context.
Their snapshot reads, safe indexing and optional camera settings are not copied.
The original death condition reads the signed motion count at +122. Private
`tenchu2-campaign-20261108/jp-controllers/c/{80060ad0,80061a1c}.c`,
`camera-oracle.py` and `jp-camera-oracle.jsonl` remain external analysis/evidence.
T1 `src/main.exe/CAMERA.C::{Camera,SetCameraMode,MakeCameraPosition,CameraDirection}`
at read-only revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` provides related
camera initialization, mode and local-view context, not proof of T2 layouts.

`check_camera_update.py` extends the existing owned-memory/camera/GTE fixture.
All 112 initialization cases pass retail, rebuilt and independently linked C,
including actual color-table restoration, null actors, overlapping view/position
inputs, raw mode extremes and callback mutations. Its bounded update callback
checks the full intermediate view and subsequent writes. All 5,520 existing full
camera records pass the same three builds with actual terrain and SDK math.
The recorder's world-root, underwater and view boundaries remain in that replay.

The optional dispatcher candidate agrees with every saved camera field across
all 5,520 records, but fails complete guarded comparison in 148. Every failing
record changes the fourth vector word at `800c3024` and ray callback payloads;
callback/entry counts agree. Both machines receive identical initial stack bytes
and retain later stack writes. The diagnostic continues collecting differences,
writes an ignored report and exits with failure; the default replay still stops
at the first mismatch. No pad masking, stack resets or fabricated frame storage
turn the candidate into a pass. This is bounded instruction evidence, not ordinary
mission play, rendered output or completed dispatcher recovery.


## In-game health, awareness and numeric HUD (2026-11-16)

`hud.c` recovers InitHud `80061ad0`/264, DrawHud `80061bd8`/1284,
DrawHudNumber `800620dc`/392 and ShowActorHealth `80062264`/172. These are
descriptive names verified against the JP instructions, callers and private
`jp-controllers/c/{80061ad0,80061bd8,800620dc,80062264}.c` exports. The existing
Actor, GsSPRITE, POLY_F4 and packet macros reproduce their layouts; the new header
names the verified fixed-address sprites, quads, five tracked actors and timers.
The purpose of HudQuad `800c6b50` beyond partial initialization is not established.
No T2 debug-symbol identity or original image-data ownership is claimed.

PC `crates/tenchu-core/src/tenchu2/hud.rs` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplies prior health, breath,
awareness, lifetime and sprite-order context. Its optional bandages, extra inventory
slot, safe actor lookup, unsigned digit magnitude and narrowed pulse representation
are not imported into the matching decomp. T2 retains live pointer reads, full-width
pulse arithmetic, signed INT_MIN digit behavior and the original division traps.

T1 `src/main.exe/INFOVIEW.C::{ReqLifeBar,PutLifeBar,PutLifeBarS,PutNumber}` at
read-only revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related
health-slot and numeric-sprite context. T2 uses five live actor pointers with a
separate timer array, suppresses duplicate requests without refreshing their timers,
keeps kind-mask 0xe0 entries indefinitely and uses distinct widths/blinks. Its
numeric renderer adds shadows, a special zero path and packed four-byte colors.
These differences are established by T2 instructions, not assumed from T1 names.

`check_hud.py` adapts private `tenchu2-campaign-20261108/hud-oracle.py` and
`jp-hud-oracle.jsonl`, which remain outside the PC repository's Git revision.
The owned fixture uses the existing instruction machine, saved-register/stack
checks and guarded memory. Initialization, 480 numeric cases, 352 slot-ownership
cases, 67 drawing edges and two divide-by-zero traps agree on retail, rebuilt and
independently linked C. Callback mutations verify the cached digit base and live
sprite/owner/health/radar/slot reads; trap checks retain partial writes. Original
instructions establish the single cached breath sample used by the quad geometry.

All 4,260 recorded updates in 31 sequences pass all three builds, executing 43,063
numeric draws and 322 health requests. The adapter retains state between updates,
uses actual existing item selection/pickup instructions and reproduces the recorder's
bounded reticle slices. Full guarded memory and raw sprite/quad call payloads are
compared in addition to every saved HUD field. Item-strip and notification drawing
remain preserved instructions. Sprite/quad GPU submission stays at the original
recorder boundary, so these checks do not establish rendered pixels or ordinary play.


## Item-strip and pickup-notification drawing (2026-11-16)

`item_hud.c` recovers DrawItemHud `800515b0`/444; `item_notify.c` adds
DrawPickupNotifications `80051c4c`/352 beside the unchanged NotifyItemPickup.
Descriptive names, layouts, live reads and control flow are verified against the
JP instructions, existing item/HUD callers and private
`tenchu2-campaign-20261108/jp-controllers/c/{800515b0,80051c4c}.c` exports.
No new image-data ownership or original debug-symbol names are claimed.

T1 `src/main.exe/INFOVIEW.C::{DrawItemCursor,PutNumberInline,DrawItemIcon,PutItemList}`
at read-only revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` provides related
item/cursor/notification context. T2 keeps its own 21-item traversal, five visible
slots, coordinates, rotating cursor, zero-item count suppression and front-only
notification expiry. PC `crates/tenchu-core/src/tenchu2/hud.rs::inventory` at
read-only revision `63c82b53e5b250de947b6e508a29a3a32eecbe29` supplies prior
behavior context; optional bandages, the additional slot and bounds checks are
not imported. Invalid selections freeze notifications in the original routine.

`check_item_hud.py` reuses the existing instruction/ABI/guarded-memory fixtures,
verified inventory-search model and private `hud-oracle.py` / `jp-hud-oracle.jsonl`.
168 notification and 365 traversal cases cover timer/selection boundaries,
unchecked sprite indices, live owner/inventory/queue mutation and untouched bytes.
Retail, rebuilt and independently linked C agree on full memory and call payloads.
All 4,260 saved JP updates also agree, including 4,040 notification updates and
730 pickup registrations, with actual numeric and inventory-search instructions.
The independently linked build includes all three HUD source units. State persists
between updates; GPU submission and reticle slices retain the existing recorder's
boundaries. These are instruction records, not rendered-pixel or ordinary-play
validation.


## Campaign dispatch and event-module handoff (2026-11-16)

`campaign.c` recovers RunCampaign `80062310`/1180 and `event_sequence.c` recovers
RunEventSequence `8006340c`/48. The JP instructions and private
`tenchu2-campaign-20261108/jp-controllers/c/{80062310,8006340c,800646bc,80064a34}.c`
establish dispatch, fixed module entry, live state reads, previous-area reuse and
retry/reset behavior. MissionArea names the two adjacent shorts at `8008ebe0`:
map and character. Both are written together by the preparation routine; this
structure also reproduces the dispatcher instruction scheduling. Handler contracts
are signed short as verified by call-result instructions. Names are descriptive,
not recovered debug symbols. The saved +0x7bd byte is selected_mission; sequence,
mission-start, pad-map and path data still have original-image ownership.

PC `crates/tenchu-assets/src/tenchu2/campaign.rs::{Kind,Campaign}` and
`crates/tenchu-core/src/tenchu2/campaign.rs::Run` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supply prior table, phase, failure,
retry and carry-state context. Their validated indices, graph traversal guards,
owned state and optional mechanics are not copied into this matching dispatcher.
T1 `src/main.exe/START.C::main` and `STAGE.C::StageSequence` at read-only revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supply related lifecycle/outcome
context; T2's five-kind campaign graph and save/module handoffs are verified from
its own executable. No T1 function identity is inferred from those similarities.

The wrapper calls LoadModule with the original event path at `800131c4`, then
`800d12cc` in the event overlay loaded at `800d0610`. It ignores the load return
and sign-extends the overlay status. This recovers the GAME.EXE wrapper only;
no event.bin source coverage or actual module execution is claimed.

`check_campaign.py` adapts private `campaign-route-oracle.py` and
`jp-campaign-route-oracle.jsonl`, external to the PC Git revision, using the
existing instruction machine, saved-register checks and guarded owned memory.
399 transition and 37 wrapper cases agree on retail, rebuilt and independently
linked C, including all phase classes, status extremes, live callback changes,
signed link wrap, unchecked indices, retry resets and save flags. Boundary
observations compare intermediate state as well as full final guarded memory;
ABI is checked on returning paths. All 483 saved route cases pass with the
recorder's second-pack/failure-entry stops. Phase bodies, transport and executable
handoff are supplied boundaries; these results do not establish ordinary mission
play, save execution or overlay behavior.


## Complete mission preparation candidate (2026-11-16)

`nonmatching/game.exe/mission_prepare.c` reconstructs PrepareMissionArea
`800646bc`/888 from the JP instructions and private
`tenchu2-campaign-20261108/jp-controllers/c/800646bc.c`. Every instruction matches
except the five final store/register-restore positions. The candidate does not
increase C coverage. The previous-area pair, live resource/character reads,
unconditional decrement after the matching start row, partial carry reset and
unchecked short scans are retained. `campaign-oracle.py` establishes the sixteen
statistics bytes and saved carry boundaries; its exit slice and PC carry/time
model identify the named trailing statistics word and saved health/inventory/breath.

PC `crates/tenchu-core/src/tenchu2/campaign.rs::Run::{prepare_area,finish_area}`
and `crates/tenchu-assets/src/tenchu2/campaign.rs::Campaign::first_gameplay` at
read-only revision `63c82b53e5b250de947b6e508a29a3a32eecbe29` provide prior
carry/reset context. Their safe indices, previous-area abstraction and scan start
are not substituted for T2's raw table accesses. T1 `src/main.exe/START.C::main`
and `STAGE.C::StageSequence` at read-only revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` remain related lifecycle context.
The standard GsBG layout is adapted from that revision's
`include/psxsdk/libgs.h`, checked against T2 `8001798c` construction and
`80017cb0`/`80017cd8` drawing/freeing. Only its pointer to the still-opaque GsMAP
is needed here. T2 SDK entries identify master-volume and ordering-table helpers;
no SDK function is newly counted.

`check_mission_prepare.py` adapts private `campaign-oracle.py` and all 336 rows of
`jp-campaign-entry-oracle.jsonl`, external to the PC revision. It extends the
existing instruction, ABI, boundary snapshot and guarded-memory fixtures rather
than introducing input replay machinery. SDK formatting, TIM parsing and memory
clearing execute directly. The title tests use the existing synthetic TIM builder.
310 owned cases and all saved entries agree across original, rebuilt and
independently linked draft, including successful title reads, palette edits,
background fields, callback-time alias changes and signed-short page behavior.
Full owned state, boundary order/intermediate state and returned-call ABI agree.
Transport, results, volume, background lifecycle and GPU calls remain supplied
boundaries, so neither ordinary play nor rendered output is established.


## Complete mission lifecycle and objective loop (2026-11-16)

`src/game.exe/mission.c` recovers RunMission `80064a34`/5,588 and the 24-byte jump
table at `80013350`. The JP instructions, callees, data accesses and private
`tenchu2-campaign-20261108/jp-controllers/c/80064a34.c` establish the complete
loading, equipment, actor setup, frame call order, pause, objective/countdown,
music, carry and cleanup behavior. Full text and table match with the pinned
default compiler. Names are descriptive, not debug symbols. Resource/overlay
entry declarations and data labels do not claim recovery of their bodies/data.
`80066008` is ambient sound, not frame preparation; its reads/RNG/sound calls
were reviewed before naming the mission's corresponding call.

The PC repository's `crates/tenchu-core/src/tenchu2/{campaign.rs,mission.rs,
world/mission.rs}` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplies prior mission/carry context.
T1 `src/main.exe/START.C::main` and `STAGE.C::StageSequence` at read-only revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related lifecycle context.
Neither implementation's architecture, safety guards or presumed function identity
is substituted for the T2 instructions. The private exports/recorders are external
to those revisions and remain uncommitted.

Saved selected-item `+0x7de` is verified by the mission's stores/loads at actor
`+0x1a`; the older campaign recorder calls this field "breath" incorrectly. Actual
actor breath remains `+7`. The initialized MissionStats pointer `8008e46c` contains
`800107e0`, identifying its `+8` byte with SaveState detections at `800107e8`.
This counter is also incremented by the healing/power cheats and decremented by
certain stealth attacks. The old drain_attacks name was therefore too narrow.
The complete loop establishes the five leading statistics byte names and the
controller mapping byte. All renamed existing C users retain exact code.

`tools/check_mission.py` adapts private `mission-oracle.py`,
`jp-mission-oracle.jsonl`, `jp-mission-population-oracle.jsonl`, `campaign-oracle.py`
and `jp-campaign-exit-oracle.jsonl`. It extends existing bounded instruction, ABI,
owned-memory and synthetic TIM helpers; it adds no raw-input recording framework.
346 owned startup/complete-exit/pause/reset cases and 1,200 music/radar cases
agree on original, rebuilt and independent C. All 240 saved population records,
1,800 objective cases / 19,944 condition/countdown steps and 600 carry/time records
also agree. Objective states are supplied at the original collision boundary after
executing startup; exit records retain their original arithmetic slice. SDK
formatting, TIM parsing, memset, distance/direction arithmetic and RNG execute.
Resource loading, overlays, actor bodies, presentation and audio hardware remain
observed/supplied boundaries. Their call order and full owned state are checked;
these fixtures do not establish ordinary play, hardware output or complete game
recovery. Uninitialized caller-register/history/reset-time behavior is explicitly
retained and tested with controlled caller stack contents, not silently repaired.


## Mission ambient sound scheduler (2026-11-16)

`src/game.exe/audio_ambient.c` recovers UpdateAmbientSound `80066008`/572.
The JP instructions and private
`tenchu2-campaign-20261108/jp-controllers/c/80066008.c` establish the interval
table, signed timer comparisons, RNG order, alternating voice slots, map 21/23
variants and pitch reset. Text matches with the default compiler profile. Names
are descriptive; the original interval table retains original-image ownership.
PC `crates/tenchu-core/src/tenchu2/audio.rs::Audio::ambient` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplies prior algorithm context.
Its initial-note assumptions and owned audio architecture are not substituted for
the live short globals in T2. T1 `src/main.exe/SEMNG.C::SoundEx` at read-only
revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related sound
context, not evidence of a matching ambient function.

`tools/check_audio.py` extends its existing instruction/ABI and guarded-state
fixtures with independently linked ambient C. Its 880 owned cases cover interval
zero/negative/positive behavior, signed timer wrap, every variant/pitch outcome,
unchecked map indices and short voice/note wrap. Actual SDK RNG and matching
PlaySoundEffect execute; the previously reviewed key-on/off boundary observes
complete hardware-call arguments. The private `audio-oracle.py` and
`jp-audio-oracle.jsonl`, external to the PC revision, supply all 8,000 saved calls
with persistent state, including 2,675 ambient operations. Retail, rebuilt and
independent ambient C agree on RNG, voice/timer state, call order and guarded
memory. These are instruction records, not hardware audio or ordinary-play
validation. This supersedes the older audio section's ambient-source boundary.


## Complete actor update/draw traversal (2026-11-16)

`src/game.exe/actor_frame.c` recovers UpdateAndDrawActors `8001c8f0`/712 from
the JP instructions, called routines/structures and private
`tenchu2-campaign-20261108/jp-controllers/c/8001c8f0.c`. Every instruction matches
under the default compiler profile. The existing reviewed `include/scratchpad.h`
macros express its 24 inline stack-switch bytes; the other instructions compile
from scalar C. Post-incrementing the actor index inside the update call reproduces
the original pointer induction and its extra move. No instruction patches,
padding, volatile barriers or custom optimization flags are introduced.

T1 `src/main.exe/HUMAN.C::{ControlHumanoid,draw_visible_characters_}` at read-only
revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related visible-list,
model and weapon-drawing context. T2's mode/bias policy, shadow stack and trail
sampling differ and come from its own instructions. PC
`crates/tenchu-core/src/tenchu2/world/{frame.rs,ribbons.rs}` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplies earlier update/sampling context.
Its effect-owned ribbon traversal and world-state architecture are not copied.
Names remain descriptive, not recovered T2 debug symbols. The weapon radius gate
is the short at +30; trail slots advance only after a successful emission.

`tools/check_actor_frame.py` extends the existing UpdateMachine boundary fixture,
ThinkingMachine ABI check, owned-memory helpers and weapon-trail checks. 251
drawing/shadow/weapon cases, 442 sampling/ring steps and sixteen callback-mutation
cases compare full owned state, call order, scratchpad guards and returned ABI
between retail, rebuilt and independent caller C. Part-mask/attack-index edges,
live versus cached pointers, projected short depth and aliased trail buffers are
covered. Actual UpdateWeaponTrail executes, including forty samples over twenty
frames. Projection and model/shadow submission are supplied boundaries.

24 additional cases run actual UpdateActor through the recovered caller, with
the existing physics/input/pose/terrain boundaries. All 10,000 private
`jp-actor-tail-oracle.jsonl` rows also retain their recorded observations through
that caller. Those records and their `actor-tail-oracle.py` recorder are external
to the PC revision. These are bounded instruction records, not ordinary-play,
rendered-pixel or complete-callee validation.


## Complete actor activation policy (2026-11-16)

`src/game.exe/actor_activation.c` recovers UpdateActorActivation `8001e318`/2,092
from the JP instructions, actor layouts/callers and private
`tenchu2-campaign-20261108/jp-controllers/c/8001e318.c`. Text matches under the
unchanged compiler profile. T1 `src/main.exe/WORLD.C::ActivateHumans` at read-only
revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies the related activation
algorithm and home-reset context. T2's budget, fixed partitions, corpse priority,
range/heading gates and stale activation quota come from its own instructions.
PC `crates/tenchu-core/src/tenchu2/world/activation.rs` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplies prior algorithm context;
optional visibility/keep-active behavior and the PC world architecture are not
imported. Names are descriptive, not recovered T2 debug symbols.

The writes in PresentFrame `80017280` and SwitchDrawingBuffer `800174c4` establish
`DrawPacketBytes` at `8008ea90`: the SDK work pointer minus the current drawing
packet page. The two pages have 0x14000 bytes each; activation reserves 5,000 bytes
before estimating per-actor cost, then subtracts another actor and narrows to a
signed short. This global does not measure elapsed time. GsRVIEW2's first four
words also establish why the cached eye vector includes the live look-X field as
its fourth word, while later heading arithmetic rereads the view globals.

`tools/check_actor_activation.py` adapts private `activation-oracle.py` and all
1,000 `jp-activation-oracle.jsonl` twelve-actor cases, external to the PC revision.
It reuses ThinkingMachine's ABI checks, existing owned-memory and SDK math helpers,
and collision allocation. Retail, rebuilt and independently linked C agree on
full owned state and boundary-time arguments/order in 457 additional policy cases
and nine actual allocation/retirement/reactivation steps. These cover signed
budget/cadence edges, full 36-actor partitions, the unstable swap order, vertical
and horizontal boundaries, corpse/negative health, kind-mask/focus exemptions,
XYZ versus four-word home copies and live callback mutations. The existing action,
weapon and pose boundaries remain supplied; distance/direction and the optional
body-collision integration execute their real code. This does not establish all
callee behavior, rendered output or ordinary play.


## Complete frame presentation and buffer switching (2026-11-16)

`src/game.exe/present_frame.c` and `drawing_buffer.c` recover PresentFrame
`80017280`/580 and SwitchDrawingBuffer `800174c4`/316 from the JP instructions,
mission/loading callers, SDK call boundaries and the already-reviewed packet,
ordering-table and clock globals. Private
`tenchu2-campaign-20261108/jp-controllers/c/80017280.c` supplies earlier decompiler
context for presentation; buffer switching was recovered directly from its JP
instructions. Both match under the unchanged compiler profile. The duplicated
page handoff in presentation and integer address arithmetic in buffer switching
preserve the original compiler's control flow and addition operand order.

T1 `src/main.exe/3DCTRL.C::{InitGraphicsSystem,EndDrawing}` at read-only revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related packet ownership,
SDK submission and drawing-page context. Its SkipFrame policy and packet limits
are different; T2's signed overflow check, seven-phase late-frame policy, pending
file-read branch and one/three-tick clock changes are verified from T2 itself.
The cleared short at `8008e4de` retains an explicitly unknown name, distinct from
the local presentation mode. No T2 debug symbols are inferred.

PC `tools/retail-capture/{probe.rs,inspect_trace.py}` and
`crates/tenchu-pc/src/retail/tenchu2.rs` at read-only revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` establish the existing recording format,
entry/decision/return observations and the corresponding captured tick changes.
Those files were clean at that revision. `tools/check_presentation.py` imports
that existing trace reader; it adds no raw-input capture/replay framework.
The private `two-releases-20261110/t2-recorded/training-final/updates.ram.gz`
recording is external to that revision and has SHA-256
`a165a3b93b237ce2f94c6bbb8f928eadf05c717fb0fb27ba184a44ea59433132`.

The fixture reuses existing instruction/ABI, guarded-memory and synthetic
DMA-chain checks. 1,365 policy/arithmetic and twenty live-state mutation cases,
eighteen actual compaction/SDK descriptor cases and twenty-one persistent phase
steps pass original, rebuilt and independently linked C. SDK work-pointer
get/set execute directly. GsClearOt executes its descriptor calculations; its
low-level table fill is supplied. GPU submission, reset, waits and swaps remain
observed/supplied boundaries.

All 2,320 recorded display calls pass, including 1,511 mode-one, 694 mode-zero
and 115 mode-six decisions and the complete selected presentation state. The
recording stores lateness instead of the raw VSync return; the fixture reverses
only the known interval subtraction to supply that hardware response, then checks
the resulting decision against the captured register and tick/page transitions.
Calls start from their individual recorded states. This does not independently
validate VSync timing, pixels, other SDK bodies or complete ordinary play. Captured
RAM, movie inputs and trace data remain outside this repository.


## Graphics initialization and initial page ownership (2026-11-16)

`src/game.exe/graphics_init.c` recovers InitGraphicsSystem `8001715c`/292 from
JP instructions, its callees and private
`tenchu2-campaign-20261108/jp-controllers/c/8001715c.c`. Text matches with the
default compiler profile. The ordering origins at `80094668` and `800966a8`
are verified directly; flat OrderingTags expresses the observed 2,064-tag offset
without claiming two complete 2,064-entry allocations. SDK length eleven clears
2,048 tags per page, leaving the intervening 64 bytes outside both active lists.
The final list ends exactly at the drawing-packet base `800986a8`.

T1 `src/main.exe/3DCTRL.C::InitGraphicsSystem` and
`include/psxsdk/{libgs.h,libgpu.h,libetc.h}` at read-only revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` provide the related initialization
algorithm and SDK declarations. The T2 video-mode storage, projection wrapper,
font upload/open routines and graph/view call sites corroborate those identities;
T1's fog/world-coordinate setup, RNG handling and font settings are not imported.
Names remain descriptive and SDK-derived, not T2 debug symbols.

`tools/check_graphics_init.py` extends the existing presentation machine, ABI,
guarded-state and low-level table-fill fixtures. Twenty retained-state and six
live-callback cases pass retail, rebuilt and independently linked C. Ten more
steps execute both recovered presentation routines following actual initialization,
including normal/overflow/negative-interval page changes and reinitialization.
Video-mode storage, memset, work-pointer get/set, ordering compaction and SDK
GsClearOt descriptor calculations execute. Hardware initialization, projection,
view, font operations and the low-level table fill remain supplied boundaries.
The six-argument font request and five-argument graph setup are observed through
their real stack ABI. This is bounded instruction evidence, not pixels, full SDK
recovery or ordinary-play validation.

## Placement construction and packed patrol routes (2026-11-16)

`src/game.exe/{actor_placement_clear,actor_placement,actor_patrol_create}.c`
recover JP `80038ef0`/88, `80039358`/504 and `80039708`/272 directly from retail
instructions and their live callers/callees. All text matches with the default
compiler profile. Private `tenchu2-campaign-20261108/jp-controllers/c/80039358.c`
and `80039708.c` supplied decompiler context, not function identity or symbols.
The all-zero construction origin at `80081d44`, signed layout fields, route
stride and packed halfword writes were checked in the JP image. Names remain
descriptive; there are no T2 debug symbols.

Read-only T1 `src/main.exe/WORLD.C::load_layout` at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related layout lifecycle
context. Its storage, validation and enemy/item API are not imported. The same
WORLD.C reference in glitch research remains read-only. PC
`crates/tenchu-assets/src/tenchu2/layout.rs` and
`crates/tenchu-core/src/tenchu2/world.rs::configure_actor` at revision
`63c82b53e5b250de947b6e508a29a3a32eecbe29` corroborate the JP file layout and
placement/target/rotation order. Parser validation and PC ownership architecture
are not used in the matching source. The existing patrol-input implementation
only reads the action low byte; creation preserves the full low halfword,
including the still-unnamed high byte.

The signed-short thinking API is confirmed by this caller's LH and return-value
sign extension. Explicit unsigned interpretation inside SetupActorThinking
retains its already matched text and read-only switch data. Other callers and
all image bytes remain covered by the full build.

`tools/check_actor_placement.py` reuses `check_actor_setup`, `check_actor_thinking`,
`check_memory`, `check_models` and guarded-state helpers. Two repeated clearing
passes, 45 patrol cases, 329 construction cases and four callback mutations pass
retail, rebuilt and separately linked C. The count cases include negative/zero,
more than eight points and route indices outside the usual twenty-entry array,
using bounded owned adjacent state; no clamp is added. Callback cases establish
cached route selection, live count/home/placement reads and post-inventory count.
Ten persistent steps exercise actual allocator, models, motion, thinking/RNG,
inventory, body collision and patrol code, covering both motion-700 branches.
Synthetic resources and supplied terminal weapon equip bound that evidence;
these are not saved ordinary-play records or complete game validation.

## Complete mission actor loader evidence (2026-11-16)

`nonmatching/game.exe/mission_actors.c` expresses complete JP LoadMissionActors
`8002f6f4`/1,068 from retail instructions, its recovered constructors and private
`tenchu2-campaign-20261108/jp-controllers/c/8002f6f4.c`. The default compiler emits
the same length but differs in 99 instruction words and stack allocation
(192 bytes versus 256). It is deliberately not registered as a matching unit.
There is no evidence for the purpose of the extra retail frame storage, and no
padding or instruction patch substitutes for that missing source-level knowledge.

The read-only T1 WORLD.C layout lifecycle, PC asset layout parser and scalar world
construction references cited above supply related context. T2 instructions
establish the differing file transport, raw prefix copies, unchecked route-owner
writes, cast-filter order and live state reads. The filename constants at
800128e4/80012900 and four-word header were verified directly. File format
validation from the PC asset parser is not imported into the game routine.

`tools/check_mission_actors.py` reuses the existing placement/ABI/guarded-memory
fixtures and `tools/disc.py` File/volume_files reader. 149 constructed cases cover
sequence formatting, unsigned save difficulty, argument-selected cast, cast
sentinels beyond sixteen elements, wrapping depth/seven-tenths arithmetic and
negative/out-of-range route aliases. Five supplied callback mutations check
cached start, file-free order, player-pointer reload, later live placement/cast
reads and late depth selection. Two complete calls execute the actual allocator,
player/placed actor, model, motion, thinking/RNG, inventory, collision and patrol
bodies over synthetic resources; file transport and terminal equip are supplied.

All 56 JP seq*.lay files found among sequences 0..299 were checked for all three
characters: 168 calls and 765 accepted placements agree across retail, rebuilt
and independent draft. They use the cast data from the verified game/datamng.bin
module at load address 800d0610, whose identity is recorded in config/images.json.
That module owns the runtime cast table at 800d82ac; GAME.EXE alone does not
initialize it. Full file tails (3,616- or 7,000-byte inputs) and owned neighbors
are compared, while actor construction remains bounded in these disc cases.
The placement fixture now also loads the hash-checked module, so its integration
passes use the original loot data alongside supplied model/motion resources.
These checks are not an input replay or proof of complete ordinary play. All
assets, modules, generated code and RAM remain outside Git.

## Placed actor reset, retirement and registry ownership (2026-11-16)

Seven new matching C units recover JP `80038f48`/64, `80038f88`/104,
`80038ff0`/532, `80039204`/100, `80039550`/440, `80039818`/60 and `80039e90`/92.
Names are descriptive: FindFreeActorPlacement, RemoveAllPlacedActors,
ResetPlacedActor, ResetAllPlacedActors, RemovePlacedActor, FreeActorPatrol and
ClearActorPlacementRoute. Retail instructions and the recovered allocator,
model, motion, collision and placement callers establish their semantics;
there are no T2 debug symbols. All text is exact with the default profile.

Read-only T1 `src/main.exe/WORLD.C::{leLayoutEnemy,leRemoveEnemy,DestroyTraceLine}`
at revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related placement
lifecycle context. T1's grouped humanoid rebuild and two-allocation trace layout
differ from these T2 routines and are not imported. The JP registry swap, optional
flat patrol free, late placement-ID lookup and shared-route header clearing are
verified from T2 itself. ActorUnknownE848 is now typed as an Actor pointer from
its comparison with the selected registry entry; the field's broader identity
remains unresolved. No additional purpose is inferred from its zeroing sites.

`tools/check_actor_placement_lifecycle.py` reuses the existing placement,
checked ABI, guarded memory, synthetic model/motion and actual allocator helpers.
Six conditional patrol-free, 65 route/slot, 29 removal and 145 reset cases,
six callback mutations and two live traversal cases pass original, rebuilt and
independently linked source. Cases preserve duplicate weapon pointers, missing
registry entries, nonpositive counts, the final freed actor's retained ID,
unmodified final registry slots, shared routes, position/home pads and optional
free flags truncated to sixteen bits. Callback cases exercise later resource
slots, registry/count replacement and post-inventory route changes.

Fourteen complete creation/reset/middle-swap/removal steps additionally execute
actor, model, motion, thinking/RNG, inventory, body-collision and allocator bodies.
They allocate actual weapon models, including duplicate references, and verify
that only old patrol allocations retained by no-free reset calls remain used.
The hash-checked JP data module supplies the original tables; model and motion
resources are synthetic and terminal weapon equip is supplied. This establishes
bounded lifecycle behavior, not reachability of every edge during ordinary play,
rendered output or completion of the game. Assets and generated evidence remain
outside Git. Existing thinking/input fixtures and every image still pass.

## Matching terrain height query (2026-11-16)

The earlier height-query draft is now `src/game.exe/terrain_height.c` and owns
all 1,392 bytes of JP GetTerrainHeight at `8002d960`. Retail instructions and
the existing terrain records remain authoritative. Read-only T1
`src/main.exe/CONFLICT.C::{ComputeAreaLevel,GetAreaMapLevel}` at revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was rechecked for algorithm context;
its inclusive bounds, span-plus-one arithmetic, narrowed result and different
cache policy are not substituted for T2. The PC terrain and MCD references
recorded in the earlier terrain-height section still supply layout context.

The recovered loop skips rejected nodes before mode/mask/slope processing.
A single flags local serves cache eligibility, then slope classification after
that cache decision is finished. Those source changes reproduce the original
control flow and register allocation, including the 16-byte stack frame, with
the default GCC 2.8.1/maspsx profile. Every instruction byte matches; no additional
assembly, padding, volatile barriers, patched instructions or compiler options
were introduced. Names remain descriptive reconstructions, not debug symbols.

`tools/check_terrain_height.py` now executes retail, rebuilt and separately
linked matching C, and all floor/ray/shared-probe comparisons include all three.
Its 921 existing edge cases pass, retaining signed narrowing, masks, slope
selection, quarter buckets, failure-path cursor state and base/cache semantics.
The two existing JP terrain datasets both pass with actual state carried between
records: 92,000 floors, 23,000 rays, 34,500 probes and 11,500 traversals in total.
The bounded VectorNormal GTE model is unchanged. The separate probe and ray
fixtures also pass their existing 371/144 and 809 owned cases respectively.
ProbeTerrain and TraverseTerrainRay retain their recorded nonmatching source
boundaries. These checks establish instruction behavior, not complete ordinary
play. Original disc content, saved records and generated outputs remain ignored.

## Matching terrain probe and traversal (2026-11-16)

The earlier probe and traversal drafts are now `src/game.exe/terrain_probe.c`
and `src/game.exe/terrain_traversal.c`, matching JP `8002ded0`/772 and
`8002e1d4`/1,152 respectively. Read-only T1
`src/main.exe/CONFLICT.C::{GetAreaMapVector,GetAreaMapPassage}` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related algorithm context.
PC `crates/tenchu-core/src/tenchu2/terrain/probe.rs` and the terrain traversal
reference recorded earlier, at `63c82b53e5b250de947b6e508a29a3a32eecbe29`,
corroborate T2's distinct semantics. The private `jp-game/c/8002e1d4.c` was
rechecked as analysis only; retail instructions remain the matching authority.

Capturing the centre category in the initial transition lookup reproduces the
probe's first store/address schedule. An early continue after missing or blocked
material rejection keeps the subsequent ledge decision separate and reproduces
the original option reload. Traversal's distinct initial-miss and blocked-path
returns preserve its duplicate address load and delay slot. Both match under the
default profile without compiler-only padding, barriers or instruction changes.
The probe's six genuine stack-switch instructions (24 bytes) retain the earlier
documented scratchpad provenance; they are separately disclosed as inline
assembly within this C unit. Its 56-byte frame and traversal's 48-byte frame agree.

`check_terrain_probe.py` passes its 371 supplied-height boundaries, 144 synthetic
map cases and 17,250 sequential JP records on retail, rebuilt and independent C.
`check_terrain_rays.py` now independently links all four matching terrain bodies,
redirects ray/traversal/height entries and invokes the independent probe body.
Its owned code reservations remain outside the existing map, argument and stack
ranges. Complete buffers/context, query order, normalization inputs and restored
ABI are compared across all three machines in 809 owned cases. The SDK's bounded
GTE model and signed-add overflow checks are unchanged. The complete existing
JP datasets pass with all four C bodies together: 92,000 floors, 23,000 rays,
34,500 probes and 11,500 traversals. No result is seeded between records; only
the recorded reset and map transitions reset the cursor. These are bounded
instruction checks, not complete ordinary-play evidence. Assets, RAM, original
images and generated compiler output remain outside Git.

## Matching collision registration and iteration (2026-11-16)

`src/game.exe/model_part_collision.c` and `src/game.exe/collision_iterator.c`
now own JP SetModelPartCollision `8002e8f8`/240 and NextModelCollision
`8002edc4`/320 respectively. Read-only T1
`src/main.exe/CONFLICT.C::{InsertConflict,DeleteConflict,GetConflictResult}` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related context. Its separate
insert/delete API, byte contact results and consumed-bit iteration are not
imported. PC `crates/tenchu-core/src/tenchu2/collision.rs` at
`63c82b53e5b250de947b6e508a29a3a32eecbe29` corroborates retained slot meanings;
expandable storage, owned model IDs and multi-target extensions are not copied.
Retail T2 instructions and the recovered callers establish the matching behavior.

The registration local first holds the existing part index, then the new index
when allocation is required. This reproduces the retail load/register copy with
the original 32-byte frame. The iterator's first candidate is initialized in a
for loop whose condition combines the signed bound with the contact-bit test.
That reproduces the original loop entry, candidate arithmetic and frameless
function exactly. Both use the default compiler profile without artificial
copies, padding, assembly replacements, volatile barriers or exceptional flags.

`tools/check_collision_iterator.py` now independently links all four recovered
collision helpers, redirecting registration, generation and nearby entries and
invoking the independent iterator. Its third machine is included in every state
comparison. The existing 317 iterator, 69 generation and 163 nearby cases pass.
All 1,500 existing JP contact sequences pass with 6,000 generation/compaction
steps, 89,806 iterator/direct-query pairs, 52,748 registration/removal calls and
19,500 nearby calls. Full retained slots, model indices, cursor/distance, shared
query context, scratchpad and SDK call order are compared where applicable.
The prior bounded matrix/local-screen/44-bit transform hooks remain supplied.

`tools/check_actor_helpers.py` now links matching registration C for its existing
nine lifecycle and 45 body cases, including the capacity check before existing-slot
reuse, deferred removal and repeated registration. The remaining loot, texture
and equip cases still pass. These fixtures establish bounded instruction behavior,
not complete ordinary play or full SDK execution. Disc assets, saved records,
RAM and generated build output remain outside Git.

## Actor physics refinement and integrated terrain/contact replay (2026-11-16)

`nonmatching/game.exe/actor_physics.c` is refined against the complete retail
`8001d1d8..8001e318` instruction sequence. Read-only T1
`src/main.exe/HUMAN.C::DefaultActionHumanoid` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was rechecked for wall/contact-turn
context. Its demo stack metadata does not establish T2's local layout. The prior
PC physics/terrain/contact references and private analysis seed retain the
provenance recorded above; no new sibling code or architecture is imported.

The material category is kept as an integer after masking; blocked directions
and wall angles are captured at the retail load sites. Water depth selects one
store per branch, and wall turning captures the signed yaw before choosing its
correction. Shared contact turning and collision-top helpers make the repeated
behavior explicit. The signed result is still reused as the prop-response gate
after knockback; angle zero retains the original push interaction. The obsolete
DeathVoiceMode reference is corrected to the already identified MapStreamingBusy.

The default compiler now emits 4,416 bytes, with 44 differing instructions.
Thirty-two differences are stack references: retail reserves 104 bytes and
places the local vector at +40, while C reserves 80 and uses +24. The remaining
twelve concern the wall-turn delay slot, iterator result and prop-top scheduling
and registers. No unused storage, forced reloads, assembly patches or exceptional
compiler flags are introduced. This source remains explicitly nonmatching.

`tools/check_actor_physics.py` now compares retail, rebuilt and independent C
on every full-buffer and event-order comparison. The third machine links the
physics draft and matching height/probe/iterator C into separate checked RAM
reservations, with GP imports taken from the matching units. All 331 owned cases,
17,250 existing JP terrain updates and 20,000 existing JP contact responses pass.
The recorded `death_mode` key is preserved while its fixture address is renamed
to match the identified streaming global. Transform, defeat/audio and knockback
motion boundaries remain supplied; contacts are precomputed. These are bounded
instruction checks, not contact-generation or ordinary-play validation. Captures,
disc resources, original images and generated compiler output remain outside Git.

## Complete XA archive and playback control (2026-11-16)

`audio_volume.c`, `xa_archive.c`, `xa_play.c` and `xa_update.c` recover JP
SetMasterVolume `8001674c`/56, LoadXaArchive `80016b9c`/204, PlayXaTrack
`80016c68`/400 and UpdateXaPlayback `80016df8`/500. The callback also owns the
five-entry, twenty-byte table at `8001215c`. Text, table and the original
24/64/48/32-byte frames match with the default profile. With the earlier
stop/resume/serial-volume bodies, the complete `80016b9c..800170c0` interval
is matching C. No new assembly or compiler exceptions are used.

Read-only T1 `src/main.exe/OPAUDIO.C::{CdaPlayXA,cbCheckCD,CdaStop}` and
`src/main.exe/AUDIO.C`, at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`, supply
related CD/SPU context. T2 has a separate archive initializer, eight-byte track
table and different callback state machine; those are reconstructed from its
instructions, callers and stored fields. Private
`jp-game-module/c/{80016b9c,80016c68,80016df8}.c` exports in the existing campaign
research directory are analysis only. No exported code or game assets are copied.

T1 `include/psxsdk/{libcd,libsnd}.h` establishes the CdlFILTER shape, command/mode
constants and SDK declarations. T1's verified symbol/function tables and original
image were compared read-only: SsSetSerialAttr `8006ec04`/192 maps to T2
`80075df0`, SsSetMVol `8006ecc4`/80 to `80076230`, CdLastCom `80060734`/16 to
`80069630`, and CdControlF `800609fc`/308 to `800697fc`, with only code/data
address relocations differing. These establish bindings, not recovered SDK C.

Archive setup resets playing/state before any SDK call, retries file search only
on pointer -1, and leaves the table/base location intact on a null-path mute.
Track selection stops first, scans signed IDs until end_bcd is zero, and returns
zero/one; the earlier void declaration is corrected. Packed BCD minute/second
values are converted with the actual SDK, the 150-sector adjustment and doubling
are retained, and the end position subtracts one. Seek and position failures,
first-position versus active end-of-track behavior, repeat flags and resume from
the last position follow retail. `XaReadResetWord` names only the observed reset
at `8008ea58`; no additional purpose is asserted.

The callback's eight-byte response occupies stack +16..23. Its unaligned four-byte
copy from response +5 also reads stack +24, the saved return address's first byte.
That byte is retained in XaReadPosition.track; the three BCD position bytes remain
unchanged. The source preserves this original overread and its 32-byte frame.

`tools/check_xa.py` reuses the existing instruction/ABI, owned-memory and streaming
fixture helpers. Retail, rebuilt and independently compiled archive/play/update,
stop/resume/volume and master-volume C agree on complete owned buffers, guards,
call arguments, boundary-time state and callback registration. All 25 volume/
archive, 22 track, 383 state and five callback-mutation cases pass. Nineteen
persistent steps carry one track through setup, failed/retried seeking, the first
position, playback, resume, completion, stop and idle. Actual CdIntToPos and
CdPosToInt execute; drive commands, file search, SPU calls and VSync registration
are supplied. Existing 84 XA controls and 1,375 map-audio operations still pass.
This is bounded instruction evidence, not audio output, drive timing or ordinary
play. Original images, captures and generated output stay outside Git.

## Mission sound-bank ownership and audio setup (2026-11-16)

`audio_init.c` recovers InitAudioSystem `800166b4`/100 and ShutdownAudioSystem
`80016718`/52. `audio_effect_volume.c`, `audio_reverb.c` and `audio_bank.c` recover
SetSoundEffectVolume `80016784`/80, SetSoundReverb `800167d4`/96 and LoadMissionSound
`80016834`/480. The loader also owns the 22-entry, 88-byte table at `80012104`.
All text/table bytes and 24-byte helper / 296-byte loader frames match under the
normal compiler profile. No assembly, padding locals or compiler exceptions are
added. SaveState byte 0x0a selects stereo on zero and mono on nonzero, establishing
the `mono_sound` field name.

Read-only T1 `src/main.exe/AUDIO.C::{InitSoundEffect,SetupSE,DisposeSE}` and
`src/main.exe/game_types.h::VabHdr`, at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, provide related initialization,
transfer/retention and the symbol-derived 32-byte VAB header declaration.
T2 uses separate globals and a mission-dependent loader instead of T1's
SoundEffect object. The PC port's `crates/tenchu-assets/src/audio/bank.rs::Bank::parse`,
read at `63c82b53e5b250de947b6e508a29a3a32eecbe29`, independently identifies the
program-count offset and the fixed/program table sizes. Its parser validation
and sample decoding are not copied into the original loader. Private campaign
`jp-game-module/c/{800166b4,80016834,80076280,800789f0,80079430,800795c0,800795e0}.c`
exports are analysis references only; the original JP instructions determine
control flow, types, global reloads and arithmetic.

SDK declarations reuse T1 `include/psxsdk/libsnd.h` where available. The local
Ghidra PSX loader's `data/psyq/450/LIBSND.LIB.json` named object signatures verify
the fixed instruction bytes for SsInit, SsEnd, SsQuit, SsSetTickMode, SsStart,
SsSetMono/Stereo, SsSetRVol, SsUtSetReverbDepth, SsUtReverbOff/On and the four VAB
calls. The entire SSSTART object, including its internal start routine and both
wrappers, matches apart from relocation fields, distinguishing SsStart from the
similarly shaped SpuInitHot wrapper. The mono/stereo pair writes the same SDK
flag with one/zero. SsUtSetReverbType matches the 460 signature. The off/on
wrappers call `800794d0`, whose SpuSetReverb body matches the 470 LIBSPU signature;
the two depth interfaces call the matching SpuSetReverbDepth/ModeParam bodies.
These are signature-reference versions, not an identification of the whole SDK
revision. No SDK code is added to reviewed C coverage.

The local signature files are beneath
`/home/shana/.ghidra/.ghidra_10.3.3_DEV/Extensions/ghidra_psx_ldr/` and have hashes:

- `data/psyq/450/LIBSND.LIB.json`:
  `9b5cc5f0f57f525bfa5b4174597aa63e00745326ae0fcc6f28fba36457ced640`.
- `data/psyq/450/LIBSPU.LIB.json`:
  `d5bbcd3b7b83da43a2fdb6fa8e99ba3aaa6dc073b8fedc9b540ae731f62f9785`.
- `data/psyq/460/LIBSND.LIB.json`:
  `32ce19a3ac2cc17aef7edcce09fae8be09b505f82b49ccd9ee05dff57cb5ae9c`.
- `data/psyq/470/LIBSPU.LIB.json`:
  `92601a8b9a1f051bacac8670c9644462906969151f828bb64a2ff79a1832eaa0`.

The loader mutes before closing/freeing the prior bank, reloads its pointer after
SsVabClose, and applies mono/stereo even when a negative character unloads only.
Nonnegative characters set note 36; 255 selects the menu path, while other values
index the original unsigned prefix bytes. The signed map feeds formatting and
the narrowed map-minus-one switch. Open-head failure narrows to short -1 before
SystemOut. The unsigned program count gives `0xa20 + 512 * ps`: transfer starts
there, completion is requested before resizing, and only this header allocation
is retained. The reverb choices and VSync(30) precede master/default-effect volume
restoration. Negative effect-volume requests read the saved byte without invoking
explicit-zero key-off. Reverb decides bank availability before entering the SDK.

`tools/check_audio_bank.py` reuses the existing instruction, ABI, guarded-memory
and allocator fixtures. Retail, rebuilt and independently linked audio/master/
allocator C pass 72 volume/reverb, eight setup/shutdown, 139 bank-load, six callback
mutation cases and nine persistent lifecycle steps. Checks include signed argument
narrowing, all mission reverb selections, menu paths, program counts 0/1/127/128,
signed SDK bank IDs, failed opens, retained header payload, freed sample capacity,
neighbor allocation guards, complete owned state and boundary-time call order.
Mutations check the live post-close pointer, late saved volume, captured header
size, explicit-volume store and captured reverb decision. Callback addresses in
the independent setup unit are normalized to their retail identities.

Actual sprintf, free and reallocation instructions execute; file contents, SPU
operations, VSync and cleanup registration are supplied. SystemOut on failed
bank opening is an explicit stopping boundary. The carried sequence covers init,
mission load, saved-zero/explicit-zero volume, reverb, volume restore, unload,
shutdown and a no-bank reverb request. These checks establish neither audible
output nor SPU transfer timing or ordinary play. All original assets, signature
files, private exports and generated compiler output remain outside Git.

## Mission item resources and image preparation (2026-11-16)

`item_image.c` recovers PrepareItemImage `80051f64`/288. `item_init.c` recovers
InitMissionItems `80052084`/1,412 and FreeMissionItems `80052608`/32. All bytes
and the original 32/296/24-byte frames match with normal compiler options. The
initializer reuses its selection/record scalar and gives the notification loop
a signed-short empty-item value; no padding, fixed registers, volatile barriers,
patched instructions or special compiler flags are used.

The primary evidence is the JP instruction stream and its callers/data accesses.
The existing private campaign `jp-game-module/c/80052084.c` export supplies analysis
context only. Read-only T1 `src/main.exe/3DCTRL.C::{LoadTIM,LoadTIMpackAndFree}` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies related TIM and archive-lifetime
context; the current T2 `image_load.c`, `image_bundle.c` and `pointer_bundle.c`
establish the already verified parser, normalization and ownership behavior reused
here. T2's separate image descriptor at `800c62c0` is written without uploading
pixels or synchronizing the GPU. It scans only the first 16/256 CLUT entries;
an existing nonblack blend-marked entry suppresses palette rewriting. Otherwise
nonzero colors gain bit 15, including retention of transparent black. The descriptor
mode is masked to two bits, and no-CLUT images retain the prior CLUT fields.

Read-only PC `crates/tenchu-assets/src/tenchu2/{items,effects}.rs`, at
`63c82b53e5b250de947b6e508a29a3a32eecbe29`, corroborates the 65-entry item archive,
model paths, fallback shuriken model, five colored-rice models and arrow/mine
aliases. The original instructions determine the order, exact indices, allocation
sizes and lifetime behavior; the PC port's BTreeMap/owned-state architecture and
asset validation are not copied. Neither reference repository is changed.

Initialization relocates the archive and calls LoadTimBundle, which frees it.
It then reads those freed entries to construct 31 templates before another game
allocation, and explicitly frees the archive pointer again. Both frees and the
retained-data reads are preserved. The optional map texture follows. The map
exploration buffer is cleared for exactly 48 bytes; the sequence-start scan uses
signed shorts and can select the preceding record when no start qualifies. A
completion time in 1..59998 sets MissionMapRevealed, whose use at `80058ce0`
independently verifies the fully revealed map-cell selection.

The 32-slot item pool is allocated before 22 model loads. The shuriken model
initially fills all 32 ordinary slots; specific item and rice models overwrite
their assigned slots, while the two shared aliases are copied after the last
model load. Concealment is cleared. Only the item tags of the four notification
records are set to -1; their ticks survive. ResetItems initializes handlers, free
pointers, live-list link and marker pointers while retaining object payload. The
mission teardown wrapper invokes that reset and does not release allocations.

`tools/check_item_resources.py` reuses the existing synthetic TIM/model builders,
template and model expectations, allocator layout checks, guarded-memory/ABI
machine and GPU boundary. Retail, rebuilt and separately linked item, allocator,
bundle, image, template, model and pool C agree on eighteen image cases and 37
complete initialization/teardown pairs. Comparison includes every owned heap
byte and global guard, descriptor and palette contents, template padding,
relocated model headers, complete model instances, allocator chains, notification
timers, retained pool payload, call order and upload bytes. The preparation calls
explicitly observe that the archive block has already been freed. Later pool and
model allocations reuse that storage, with the overwritten bytes checked too.

Cases include first/last mixed CLUT entries, transparent black, second palette
banks, no-CLUT descriptor retention, upper mode bits, all three character banks,
zero/one/five/eleven-entry prefixes, negative sentinels, signed map IDs, completion
times at signed extremes and 0/1/59998/59999, already relocated archives and a
supplied file-boundary mutation of the arrow model before the final alias copy.
Each setup is followed by a teardown with a live list, consumed free cursor,
nonempty handler and marker, verifying reset without freeing model/pool storage.
Actual sprintf, allocator, relocation, TIM/SDK parsing, template construction,
model construction and item reset execute; file acquisition and GPU operations
are supplied. No disc transport, rendered pixels or ordinary play are claimed.
Assets, captures, private exports and generated output remain outside Git.


## Mission-map drawing draft and packet/state evidence (2026-11-16)

`nonmatching/game.exe/mission_map.c` reconstructs the complete `80058ae0`/2,084
function. Its normal-profile text size and 144-byte frame agree; 123 instructions
remain different. This draft adds no matching coverage. The JP disassembly is
the primary source, with the read-only private campaign
`jp-game-module/c/80058ae0.c` export used only to identify the initial control/data
flow. The prior matching item update, rice placement/control and reset establish
the exploration and marker ownership. No T2 debug symbols are assumed.

Read-only T1 `include/psxsdk/libgpu.h` and `libgte.h` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` provide the SPRT_8, POLY_F3, LINE_F2,
DR_MODE and CVECTOR layouts. Packet lengths, GPU commands and the
SetDrawMode binding at `8006f4d0` are verified directly against T2 instructions;
its null texture-window argument writes a zero second command word. The existing
DMA-tag macros and work-base accessors are reused. No SDK C coverage is added,
and neither reference repository is changed.

The recovered table at `80083d5c` holds six four-byte marker colors. The five rice
slots use the first five; the player arrow uses the last. The command at
`80084018` contains seven input masks and a signed -1 sentinel, followed by zero
words. Progress at `8008e990` is tested against the current mask before checking
completion, so another input at step seven advances to eight. Before completion,
wrong input other than bit zero resets it; after completion it is retained. The
last-draw tick at `8008e994` is updated only on a nonzero map, and signed elapsed
time >=4 resets progress. The no-map branch reads no actor input and draws nothing.

Each nonempty map draw places a mode packet in ordering slot four, 300 SPRT_8
packets at screen coordinates (-80,-60)..(72,52), a POLY_F3 player arrow in slot
three, optional pairs of LINE_F2 rice markers in slot three and another mode
packet in slot four. Hidden tiles use the lower half of the texture; explored,
previously completed or command-revealed cells use the upper half. Only the
first 45 exploration bytes are read. Sixteen-bit coordinates retain wrap and
are not clipped. Blinking uses game-tick mask 0x08. The original layer/scaling
and color tables remain owned by the input image rather than copied into Git.

`tools/check_mission_map.py` extends the existing instruction-fixture machinery,
using real SDK draw-mode setup, work-base access, trigonometry and independently
linked matching GetMoveSpeed with the separately linked drawing draft. Retail,
rebuilt and draft pass 500 returning cases and 22 carried command steps. Cases
cover all 24 map selections including map zero, the actual multi-floor boundaries
in maps four and 22, absent/mixed/all rice markers, revealed/hidden/mixed cells,
signed scale and coordinate extremes, division around zero, narrowed coordinates,
exploration bytes aliased to the packet buffer, held/new/mixed input edges,
command completion/sentinel behavior and signed tick wrapping.

Six explicit SDK-entry mutations verify captured player position and arrow color,
reloaded player/yaw and map fields, late rice pointers/colors and blink tick. Three
unterminated layer searches stop at the first record outside the supplied array,
comparing partial packet chains and unchanged work cursor rather than inventing
a clamp or successful return. A permanent memory-read observer is installed before
translation so Unicorn's cached blocks retain that stopping boundary. Complete
owned memory and guards, packet payloads and tags, ordering links, call arguments,
return values and preserved ABI on returning paths are checked. Actual rendering,
disc assets, controller replay and ordinary play remain outside this fixture.
Private exports, original tables and generated/compiler outputs remain outside Git.


## Background texture cells and allocation lifecycle (2026-11-16)

`src/game.exe/background.c` recovers `8001798c`/804, `80017cb0`/40 and
`80017cd8`/92 as readable matching C. JP instructions and callers are primary;
the read-only PC campaign export
`private/tenchu2-campaign-20261108/jp-game-module/c/8001798c.c` at
`63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied initial data-flow context.
Names describe the verified behavior; no original T2 symbols are assumed.

T1 at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies GsCELL, GsMAP and
GsBG declarations from `include/psxsdk/libgs.h`, and the GetClut declaration
from `include/psxsdk/libgpu.h`. The related SetupBG/DrawBG/DisposeBG in
`src/main.exe/3DCTRL.C` were reviewed, but their fixed work buffers and ownership
are not T2's four-allocation implementation. The T2 structure sizes and offsets
are established by its instructions and matching compilation. The sibling
repositories remain unchanged.

The GsSortBg binding at `80070db0` also agrees with the local Ghidra PSX loader's
`data/psyq/450/LIBGS.LIB.json`, `2D_BG0.OBJ`, label GsSortBg at offset zero.
That signature file has SHA-256
`69b7e8b260e2b57433f2ac50a4ed91eae219a128cb9bee7369d18d66f5826f37`.
All 2,081 fixed bytes of its 2,128-byte signature agree; relocation fields are
masked. This identifies the routine, not the SDK version of the complete image.
GetClut at `8006f2f0` is verified directly from its packed CLUT-coordinate
instructions. Neither SDK binding adds recovered SDK C coverage.

Creation allocates the background, map, texture cells and index array separately.
Dimensions and centers retain signed-short storage and signed division; cell
counts and indices narrow to signed short even though map dimensions are unsigned
short. The mode is not sanitized. Empty grids still allocate both arrays, and a
failed allocation enters the allocator's existing fatal path with earlier
allocations retained. Each 16-pixel cell retains the original texture-coordinate
wrap, page setup, subsequent CLUT read and zero flag. Drawing forwards an unsigned
16-bit priority to the current ordering table. Disposal reloads the map before
each dependent free and releases background storage last.

`tools/check_backgrounds.py` reuses guarded owned-memory, ABI and allocator
fixtures. Retail, rebuilt and independently linked background plus allocator C
pass 61 construction/drawing/disposal cases, including eight fatal allocation
boundaries, ten priority edges and seven explicit call-boundary mutations.
Actual allocation/free, GetTPage and GetClut execute; GsSortBg is a supplied
submission boundary. The independent allocation ledger and expected cell model
check all owned heap bytes, descriptor/global guards, preserved structure padding,
allocation/coalescing chains, call arguments/order and normal-return ABI.

Cases cover zero and 2,047-cell grids, signed dimension and cell-count boundaries,
unusual mode/shift values, page/palette edges, each allocation failure stage and
small unsplit tails. Mutations exercise descriptor reads after allocation,
background dimensions before division, map dimensions after allocation sizing,
palette changes during texture-page setup and live map/descriptor reads between
cells. Disposal also changes the background's map at the first free boundary,
verifying subsequent pointer reloads and the retained original map allocation.
The existing graphics fixtures still pass. No GPU pixels, disc transport or
ordinary-play evidence are claimed; assets, private exports, signatures and
generated build output remain outside Git.


## Decoded CD signal-level helper (2026-11-16)

`src/game.exe/xa_level.c` recovers `800170c0`/156 as GetXaSignalLevel. Its name
is descriptive, based on the Japanese instructions and the identified SDK call;
no T2 debug symbol or imported T1 implementation is assumed. It matches with
the original 24-byte frame and ordinary compiler settings. The short cast on
the variable return arm retains the original conditional return sequence.

SpuReadDecodedData at `80074b60` matches `S_RDD.OBJ`, label offset zero, from the
local Ghidra PSX loader's `data/psyq/450/LIBSPU.LIB.json`. The signature file has
SHA-256 `d5bbcd3b7b83da43a2fdb6fa8e99ba3aaa6dc073b8fedc9b540ae731f62f9785`;
all 99 fixed bytes of its 112-byte signature match, with relocation fields masked.
This identifies the routine without assigning a version to the whole image.
T2's SDK body independently confirms mode five requests the 2,048-byte CD data
portion and returns a boolean derived from SPU status bit 0x0800. The game header
keeps the SDK destination opaque and the global sample array unsized; no unused
voice-data structure or unverified allocation extent is introduced.

The game chooses sample offset `(1 - result) * 256`, then accumulates sixteen
signed-halfword magnitudes at four-sample intervals across the first 64 entries
of that half. It widens -32768 before absolute value, divides the sum by 1,024
and returns at most 99. It does not average all decoded samples or combine the
two CD channels. The original buffer and SDK code remain in the input image;
SDK naming does not count as recovered SDK source.

The existing `tools/check_xa.py` fixture now includes independently linked signal-
level C and 1,108 additional cases. Both SDK return values, all 512 possible
single-impulse positions in the sampled channel, signed extremes, sum division
boundaries, the 99 cap and deterministic mixed buffers pass against the retail
instructions. Unsampled entries and the second channel are populated too. An
observer installed before execution checks the exact ordered halfword reads.
A supplied SDK boundary writes synthetic decoded data and returns the half bit;
complete buffer, guards, existing XA globals, argument order and preserved ABI
are checked. All existing archive/volume, track selection, state transition,
callback mutation and persistent lifecycle cases continue to pass. No hardware
DMA timing, audible output or ordinary-play validation is claimed. Generated
output, SDK signatures and original game data stay outside Git.


## Mission results, records/rewards and number drawing drafts (2026-11-16)

`nonmatching/game.exe/mission_results.c` recovers the full `8006343c`/3,972 body;
`nonmatching/game.exe/result_number.c` recovers `800643c0`/212. Normal-profile
compilation emits 3,984 and 216 bytes with the original 736/32-byte frames.
Instruction selection, scalar allocation and scheduling remain different, so these
are not counted as matching C. JP instructions are primary. Read-only private
`jp-game-module/c/8006343c.c` and `800643c0.c` exports in the PC campaign research
at `63c82b53e5b250de947b6e508a29a3a32eecbe29` supplied initial control-flow context.
The same revision's `crates/tenchu-core/src/tenchu2/progress.rs` corroborates the
score, record and reward behavior. Its bounds checks, fallible interface and owned
state architecture are not copied into the retail source reconstruction.

T1 `src/main.exe/STAGE.C::calculate_score` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed for scoring context.
Its clamped score/components and training policy differ from T2's signed-short
score, detection adjustment and special sequence rules, so the T1 algorithm is
not substituted. That revision's `include/psxsdk/libgpu.h` supplies LoadImage2 and
StoreImage2 declarations. Their T2 bindings at `8006ecd8` and `8006edc4` each
match all 189 fixed bytes of their 236-byte slices in the local Ghidra PSX loader's
`data/psyq/450/LIBGPU.LIB.json`, SYS.OBJ offsets 10952 and 11188. File SHA-256 is
`175968ac069f4b0ed6c7266b1c082618d19b49dbb67ef1970149b89335bfaf16`.
The full SYS.OBJ signature differs; only these function slices are identified.
No whole-image SDK version or recovered SDK C coverage is inferred.

The new names cover the number sprite at `8008ebe4`, six format strings, three
result-image paths and seven two-byte reward entries at `80085bd4`. Types and
access widths follow the JP loads/stores. Original tables, paths and formats stay
in the user's image. The existing save-state, statistics, sequence, sprite,
background and drawing-page types are reused, with no duplicated game-state model.
Neither sibling repository is modified.

The draft preserves full-screen grayscale conversion before the nonzero-mode
return; palette entry fifteen's high-bit edits; background draws at priorities
one and zero; numeric/rank slicing; separate score and rank narrowing; mission
207's wrapping guard-count subtraction; mission 211's special rank; and record
replacement by rank, then time. The next record is opened without clamping at the
end of a character or the complete 33-record table. Low ranks use repeated RNG
selection from indices 1..21, including rejected locked supplies and extra reward
rejections. High-rank awards retain their original no-add policy near saturation.
Carried inventory, total grand-master count, all-character item unlocks and the
two completion flags preserve their original order. Sequence traversal and failed
reward selection remain unbounded; no artificial success or error path is added.

The input latch is deliberately not initialized: retail saves incoming S7 and
first tests that caller-held value after reading the pad. Both the complete draft
and retail retain this behavior in the checked calls. Number rendering accepts
all nonzero bytes, maps '+'/'-' to glyphs ten/eleven, skips spaces while still
advancing X, narrows texture V and coordinates, reloads the global sprite between
calls and restores the initial V through the final live pointer.

`tools/check_mission_results.py` reuses the private `results-oracle.py` and all
600 `jp-results-oracle.jsonl` records in place. It follows the recorder's original
score-phase entry and presentation bypass. The same region of the committed C
draft is extracted into an ignored, independently compiled fixture wrapper;
this replay verifies score/rank/new-best, formatting inputs, complete save and
statistics state, retained bytes, guards and RNG order. The previously omitted
record after the three character tables is explicitly owned and checked too.
Partial-entry replay is not described as full-function ABI or presentation proof.

Twenty complete-entry cases separately run retail, rebuilt and independently
linked results plus number C. Each verifies 240 raw framebuffer rows, covering
all 65,536 RGB555/high-bit combinations, both drawing pages, nonzero signed modes,
all four exit results, an initially held key and an explicitly zero caller latch.
Entire file/palette buffers, number/rank/background records, drawing globals,
resource and submission order, save/statistics state and guards are checked.
Normal cases use the shared saved-register/stack/GP verifier; the explicit S7-zero
case checks preserved S7, stack and GP directly. Twenty-two number-only cases
cover every nonzero character byte, empty/embedded-NUL strings, signs/spaces,
zero/large heights, narrowed coordinates and live pointer/text mutations during
submission. Actual TIM parsing/image preparation, sprintf and RNG execute.
File acquisition, allocation/free, GPU operations, sound, VSync/pad results and
final PresentFrame are supplied boundaries. No displayed pixels, hardware timing,
ordinary-play validation or matching-source increase is claimed. Assets, captures,
private exports, signatures and generated/compiler output remain outside Git.

## Mission failure screen (2026-11-16)

`src/game.exe/mission_failure.c::RunMissionFailure` recovers the complete JP
`80064494..800646bc` body: 552 bytes, including its 80-byte frame and 40-byte
formatted image-path buffer. The private analysis seed is
`../tenchu-shinobi-gaisen-pc/private/tenchu2-campaign-20261108/jp-game-module/c/80064494.c`.
Every instruction and the campaign callers are checked against the hash-verified
GAME.EXE; the decompiler's unreachable-block simplification is not substituted
for retail's conditional fade assignment. Input is promoted from ReadPadPorts'
signed-short result, and the character suffix is captured before clearing the
background colors. These ordinary used locals reproduce the original load order
and register allocation without padding or compiler-only storage.

The PC repository at `63c82b53e5b250de947b6e508a29a3a32eecbe29`,
`crates/tenchu-core/src/tenchu2/campaign.rs::retry`, supplies route context;
the existing matching T2 campaign dispatcher remains the authority for returned
statuses. T1 `src/main.exe/game_over_screen_.c` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed. Its sprite/archive
presentation, inventory work and state machine differ substantially; its code
and timeout are not imported. Neither sibling repository is modified.

The only new data binding is the failure image format at `80013250`. Existing
character-prefix, image-directory, music-archive/track, save-state and game-tick
bindings are reused. Strings, tables, images and music stay in the user's disc.
The screen loads the menu sound bank and character background, frees the TIM
after construction, selects XA track four, and then resets GameTick. It accepts
exact input values `0x2000`, `8` and `9` as results `-1`, `-2` and `-3` only after
a released poll and completed fade-in. Combined inputs do not count. The timeout
tests signed `idle_timeout_seconds * 30 < GameTick` before input handling and can
interrupt fade-in. Multiplication wraps in the emitted MIPS arithmetic; input
does not reset the timer. Timeout exits make no selection sound. Once an exit
is selected, subsequent input and timeout changes cannot replace it.

Fade-in submits levels 252 down to zero, and fade-out submits four through 256.
The final level is submitted before resource release, without another background
draw or interval-two presentation. Cleanup frees cells, indices, map and
background, presents with interval zero, stops XA, then unloads the sound bank.

`tools/check_mission_failure.py` reuses `check_backgrounds.py`'s complete heap,
allocation, cell/map and SDK-boundary models and the existing TIM/palette and
saved-register fixtures. It runs retail, rebuilt, and independently linked
failure/background/allocator C. All 107 complete calls pass: 45 character/input/
resource cases, 35 fade/release/combined-input and signed-return cases, 22 signed
timeout/supplied-tick cases, and five callback-time mutations. The cases include
character indices immediately outside the three-character table, initial and
fade-spanning held input, explicit high return bits, multiplication/tick overflow,
equal versus exceeded deadlines, zero/one/three-tick presentation schedules,
timer reset after XA selection, and live background/order-table changes.

Complete save state, heap and retained payload, allocation headers, TIM/palette,
image descriptor, globals and guards agree, as do the ordered file/upload/fade/
audio/input/presentation calls and returning stack, GP and saved registers.
Formatting, TIM parsing/preparation, allocation/free and background bodies execute;
file acquisition, GPU submission, fade drawing, audio, input and presentation ticks
are supplied. The existing campaign checker separately passes 399 owned routes,
37 event-wrapper cases and all 483 saved JP routes. Its phase-handler boundaries
remain explicit; this does not claim an integrated ordinary-play retry capture.
The complete goal and remaining source/SDK/module/play-validation work stay open.

## Main-game introduction and movie sequences (2026-11-16)

`src/game.exe/introduction.c::RunIntroduction` reconstructs JP
`80062b90..8006320c`: 1,660 exact text bytes, its 176-byte frame and the ten-entry
40-byte switch table at `80013328`. `movie_sequence.c::RunMovieSequence` recovers
`8006320c..8006340c`: 512 exact bytes and its 312-byte frame. The analysis seeds are
`../tenchu-shinobi-gaisen-pc/private/tenchu2-campaign-20261108/jp-game-module/c/80062b90.c`
and `8006320c.c`, checked against the complete retail bodies and matching campaign
callers. The PC repository is at `63c82b53e5b250de947b6e508a29a3a32eecbe29`.
Its `crates/tenchu-core/src/tenchu2/introduction.rs` supplies scalar presentation
context. Its initialized input/outcome abstraction is not copied over the original
caller-held registers, resource behavior or repeated exit-result assignment.

T1 `src/menu.exe/OPMOVIE.C` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed for decoder lifecycle,
frame counts, 16/24-bit setup and volume context. T2's module layout and interfaces
differ; no T1 body is substituted. The hash-verified `game/movie.bin`, loaded at
`800d0610`, establishes OpenGameMovie `800d0668`, DecodeGameMovieFrame `800d07ac`,
CloseGameMovie `800d088c` and SetGameMovieVolume `800d0914`. Direct instruction review
shows stream allocation/setup, MDEC frame work and returned frame counter,
stream/free teardown, and serial volume with the saved music setting for a negative
argument. These are descriptive bindings, not newly recovered module C.

GsInitGraph2 at `800728d0` matches all 89 fixed bytes of its 104-byte slice in
the local Ghidra PSX loader's `data/psyq/450/LIBGS.LIB.json`, GS_001.OBJ offset 400.
The signature file SHA-256 is
`69b7e8b260e2b57433f2ac50a4ed91eae219a128cb9bee7369d18d66f5826f37`.
The sibling SDK header's GsInitGraph declaration and T2 argument accesses inform
the five unsigned-short parameters. This identifies one SDK boundary, without
claiming recovered SDK C or a whole-image SDK version.

Introduction bindings cover two title paths, background/text formats, narration
archive and the existing 35-track-plus-sentinel table at `800812e4`. Movie bindings
cover its module/path format and thirteen frame counts at `80085ba0`. All original
strings, tables, modules and assets retain disc ownership; the introduction switch
table is generated by C and counted separately from text. Neither sibling changes.

The introduction preserves signed resource subtraction and the seven handled
resource choices. Unhandled choices leave the row and narration track in incoming
S0/S4, and the first input test uses incoming S3. Title heights divide into thirds;
the first title additionally halves its displayed height, preserving the original
slice advance and pivot. Sprite V wraps to a byte. Both title sprites draw at
priority one, with the first at Y=-50, and the signed title counter traverses 256
through -255 unless positive-phase input reverses it. Only the first sprite is
freed before the narration decision: a skipped/aborted title or missing track
returns with the subtitle allocated. No leak repair is inserted.

Narration retains the unbounded wait for XA state four, tick reset, sixteen
column ages, exact `(column + 1) * 40` launch ticks, reverse texture U, signed
coordinate/age wrapping and byte color falloff. The text width divides by sixteen
and its pivot halves that width. Each column is incremented after drawing, through
live state, and expires above age 320. Background submission precedes the fade;
the final iteration presents at interval zero before XA stop and sprite/background
release. The frame tick is reread for each column.

Narration exit requests can overwrite the returned result during fade-out.
Audio completion can replace an earlier abort with result one. A one-poll abort
on the very first narration tick changes fade 256 to zero, so another exit trigger
is needed to start its negative fade. A held second abort poll supplies that
trigger; later audio completion can also do so and replace the result. The source
preserves both observed cases and the original cleanup asymmetry.

The movie handler returns one without side effects for a zero frame count. It
loads the overlay, enables display, formats the live resource number, opens the
stream, clears background color and restores movie/master volume in retail order.
It starts at frame -1; any negative frame skips decoding on the next iteration
and becomes zero. Each iteration waits two VBlanks, presents with -1, then reads
input. Incoming S1 supplies the first prior-input value; later skip values eight
and `0x2000` require a released input, while nine aborts regardless of release.
The frame limit and resource are live, and signed `count - 3` keeps target-machine
wrapping. Cleanup silences/closes the stream, initializes graphics and 3D, clears
and rebinds map storage, clears 320 by 480 pixels and presents with interval zero.

`tools/check_introduction.py` reuses `intro-oracle.py` and all 49 existing
`jp-intro-oracle.jsonl` records in place. All 36,516 drawing snapshots, returns,
fade values, sprite geometry/color/UV/pivots and phase timing agree with the
independent model, retail, rebuilt and separately linked C. The historical
recorder advances its supplied narration clock at final presentation too; replay
retains that convention explicitly. It is not asserted to be hardware timing.
Another 195 complete calls cover 141 title/resource/caller-state cases, 49
narration/audio/tick/text-width cases and five callback mutations. Complete owned
sprite records, column array, save/global/table state and guards, resource/free
order, leaked or released sprite identities and returning ABI agree. Formatting
and column clearing execute; files, TIM/resource creation/free, drawing, XA and
input/presentation remain supplied boundaries.

`tools/check_movie_sequence.py` adds 229 complete calls: 165 resource/frame-limit
edges, 52 caller-latch/input/negative-frame cases, and twelve live module/frame/
input/cleanup mutations. It runs retail, rebuilt and independently linked movie
and map-storage C. Full 0x64000-byte map storage, its pointers and resident-map
state, save/globals/guards, complete ordered calls and returned-call ABI agree.
Formatting and map-storage initialization execute; the large memset, module
load/decoder, audio, SDK graphics, pad/VSync and presentation remain supplied.
The shared saved-register helper checks every preserved register, SP and GP even
when testing explicitly zero or high-bit incoming latches. None of these fixture
results claims displayed frames, streamed/audible movie playback or ordinary play.

## Mission loading glyphs and image lifetime (2026-11-16)

`src/game.exe/mission_loading.c::ShowMissionLoading` reconstructs the complete
JP `800627ac..80062b90`: 996 exact bytes and its 120-byte frame. The analysis seed
is `../tenchu-shinobi-gaisen-pc/private/tenchu2-campaign-20261108/jp-game-module/c/800627ac.c`,
checked against retail instructions and the matching `RunMission` callers. The
PC repository is at `8bb310cecfd2dffb0e1e5c1df7516114d83c249e`. The decompiler's
32,748-element stack array is rejected: the real frame holds sixteen halfwords
between the rectangle and saved registers. Existing graphics types and TIM/free
bindings are reused. No T1 function body is imported or inferred from a name.

The cached image pointer is at `8008e9d0`; the original path at `800130b4` names
`o:\cdimage\game\image\kuji.tim`. The existing volume reader accesses the user's
`/tmp/tenchu2-jp-20261107/files/TENCHU2/VOLUME.DAT` read-only. KUJI.TIM is 4,628
bytes, SHA-256 `3709601ffd45bab938784df242060c4b4a7d08304a2a4113298c38b357d747db`:
16-bit direct pixels, width 16, height 144, nine vertically stacked 16-by-16
glyphs. The path, asset and cache storage retain original ownership; no asset
bytes are checked in. The optional fixture takes the volume path and checks this
asset identity before using it.

Only step zero with an empty cache loads the file. Every nonnegative call parses
the current cached TIM; missing images are not repaired. Source rows advance by
sixteen pixels and glyphs by 256 pixels, independent of the descriptor width and
height. Steps below ten clear the high bit. Later steps halve the largest RGB555
channel and replicate it across all three channels. The row scan takes only its
first contiguous nonzero run, expands both ends to even pixel boundaries and
uploads at the page-dependent Y position. A zero-width/height image still reaches
DrawSync. Odd widths can expose an unwritten row-buffer word through alignment;
widths above sixteen retain the original unchecked stack overwrite.

Step zero synchronizes its colored glyph, then recursively draws gray glyphs
11 through 18, synchronizing each. Negative steps free a nonnull cached pointer
and store the free routine's result. They do not synchronize. Local descriptor
fields and the drawing page remain live across upload calls; changing the global
cache affects the next parse, not the current parsed pixel pointer. Source C
retains signed-short input narrowing and the original arithmetic grouping.

`tools/check_mission_loading.py` reuses the existing instruction machine, guarded
owned memory, allocator model and saved-register checks. It passes 730 supplied
cases plus two actual-asset loading lifecycles across retail, rebuilt and separately
linked loading/allocator C. All 65,536 pixel words are checked in both conversion
modes, including the otherwise ignored high bit. Other cases cover both pages
and noncanonical page values, short input edges, dimensions and empty tall images,
TIM modes/palettes, transparent runs, odd alignment, recursion, cached reuse,
unknown/interior cleanup pointers and repeated cleanup. Eight callback mutations
exercise image height/width/pointer, row content, drawing page and cache lifetime.

Full upload rectangles, source arguments, uploaded bytes and sixteen-word row
snapshots agree, along with complete owned TIM/local descriptor/rectangle/buffer,
heap/global state and guards. Actual SDK TIM parsing and actual allocator free
execute; file acquisition/allocation, GPU transfer and synchronization are supplied.
Returning calls preserve SP, GP and every saved register. Three missing-image cases
stop at the unchecked parser argument four; they do not claim a returning ABI.
Widths above sixteen are recorded as an unchecked boundary and are not executed
by this fixture. These checks do not establish visible output, hardware transfer
timing or ordinary-play validation.

## Main-game entry, selection and menu handoff (2026-11-16)

`nonmatching/game.exe/main.c` recovers the entire JP entry at
`80066244..800663ac`. The analysis seed is the PC repository's private
`tenchu2-campaign-20261108/jp-game-module/c/80066244.c`, verified against retail
instructions and the already recovered campaign, initialization and executable
handoff routines. Its revision is `8bb310cecfd2dffb0e1e5c1df7516114d83c249e`.
The neighboring `800663ac.c` seed supplies context for `ClearGameVram`;
`src/game.exe/clear_game_vram.c` matches all 100 bytes and its 32-byte frame.

T1 `src/main.exe/START.C::main` and `3DCTRL.C::InitGraphicsSystem` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were reviewed for entry/graphics
context. T2's campaign dispatch and shared saved selection differ, so no T1 main
body is imported. T1's SDK header gives ResetCallback's integer return and void
argument list. The JP entry at `8006acc0` matches all 44 fixed bytes of the
48-byte ResetCallback slice at offset zero in INTR.OBJ, from the local PSX
loader's `data/psyq/450/LIBETC.LIB.json`. The signature file SHA-256 is
`5db3f871c53da2419d7c0e9ea08e8594e59ed8dabeb19bb7fdbcd2d338ccb7d2`.
This identifies a supplied SDK boundary, without adding SDK source coverage.

GCC emits the original `__main` call at entry; the body at `80081180` tests the
word at `8008e438` and sets it to one only when initially zero. Its constructor
walker `800811e8` receives the same begin/end address `80012000`, an empty range.
Both original runtime bodies execute in the fixture. They remain original SDK/
startup bytes. The menu path at `80013368` is verified as
`\TENCHU2\MENU.EXE;1`; its string remains disc-owned. Existing InitFileSystem and
InitPadControl definitions receive standalone linker bindings for the new draft.

After runtime setup, main calls callback reset, CD filesystem selection, graphics,
pad, audio and map-storage initialization, clears XA archive state and clears VRAM.
It sets saved equipment flags to `0x80`, presents once and polls pad then VSync
exactly ten times. The selected character and mission bytes are read afterward,
without range checks; they index the existing eleven-entry-per-character start
table. The character assignment within that lookup preserves the original single
read and instruction scheduling. When save byte eight has bit `0x10`, main scans
consecutive sequence records until the high kind nibble is `0x30`; it does not
follow next links or bound the search. Sequence increments wrap as signed shorts.
After RunCampaign returns, main clears VRAM and launches the menu with a null
callback; if that boundary returns, main returns zero regardless of campaign result.

ClearGameVram disables display, synchronizes, clears `(0,0,960,512)` black,
synchronizes again and enables display. The rightmost 64 VRAM columns are outside
its rectangle. Main compiles to the correct 360-byte extent with only six differing
stack accesses/adjustments: its frame is 24 bytes against retail 32. Initializing
the polling counter immediately before its loop preserves retail's earlier zero
arguments; the compiler schedules the counter initialization into an earlier call
delay slot. No artificial stack storage is introduced. Main remains nonmatching
and contributes no matching C coverage.

`tools/check_game_entry.py` reuses `check_campaign.py`'s route model, guarded
save/globals/table state and boundary snapshots, plus its instruction machine and
saved-register checks. All 497 cases pass across retail, rebuilt and separately
linked main/campaign/clear C. These include all 33 saved start slots with both
resume settings and three constructor-guard values, every low-byte kind value and
three upper-byte variants, unchecked selection offsets, signed sequence endpoints
and wraparound, eight callback-time mutations, campaign phase outcomes and three
standalone clears. A read observer verifies the exact sequence addresses and
halfword loads. Two deliberately unterminated scans stop at their eighth read,
before publishing that next sequence, and do not claim returned ABI.

Complete owned save/global/table state and guards, ordered calls and boundary
snapshots, scan reads and returning registers/SP/GP agree. Constructor dispatch,
campaign routing and the clear helper execute; engine initializers, phase bodies,
pad/VSync, GPU submission and executable handoff are supplied. The fixture verifies
entry-side state/control behavior, not a complete boot, GPU output or ordinary play.

## Retained placement and route utilities (2026-11-16)

Six complete GAME.EXE bodies are reconstructed from their retail instructions:
`AddActorPlacement` at `80039268`/160, `RestartAllPlacedActors` at `80039308`/80,
`FindNearestActorPlacement` at `80039854`/328, `FindFreeActorRoute` at
`80039e4c`/68, `AppendActorRoutePoint` at `80039eec`/344 and
`SetActorPlacementThinking` at `8003a28c`/32. Each has its own matching C unit.
They use the previously verified 24-byte ActorPlacement and 132-byte ActorRoute
types, adjacent constructor/reset/patrol readers, and existing collision/math
bindings. T1 `src/main.exe/HUMAN.C` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was searched for related layout/path
helpers; no matching T1 body is asserted or imported. No private decompiler body
was used for this increment; original instructions supply the implementation evidence.

Names are descriptive. An aligned direct-call/address-word scan of all thirteen
verified images finds only AppendActorRoutePoint's call to FindFreeActorRoute
among these entry points, and no address-word references. This is not a proof of
unreachability through indirect/runtime-generated addresses. These routines are
retained game-side placement/route utilities; no ordinary mission participation
is inferred from their presence or isolated instruction checks.

AddActorPlacement calls the existing first-free search, returns -1 without reading
its position if exhausted, and otherwise sets kind/thinking, copies X/Y/Z in
retail order, stores yaw and clears the route. The old actor-index word survives.
The low halfwords of input fields are preserved. An explicit failure return
retains retail's separate successful-result schedule. The thinking setter uses an
unchecked full-width index and changes only the thinking halfword.

RestartAllPlacedActors visits all forty slots through ResetPlacedActor with patrol
release enabled. Each nonnull returned actor then receives SetActorCollision(1).
The alert timer is cleared after the full traversal, including callback changes.
The new source uses its existing GP binding and matches the 24-byte frame.

FindNearestActorPlacement captures X/Y/Z through CameraActor at `8008ebd4` once.
It considers every placement whose kind differs from -1, computes three signed
coordinate differences and low-word squared sums, and calls the original
SquareRoot0. Only a strict improvement replaces the candidate: ties keep the first
slot, and a distance equal to the supplied limit does not qualify. The output
index is always written, including -1, and the return is the selected placement
pointer or null. An aliased output is written after the entire scan. The original
56-byte frame and all saved-register choices match.

FindFreeActorRoute searches owners -1 in slots one through nineteen, reserving
slot zero. AppendActorRoutePoint ignores only placement index -1. A nonpositive
route claims the first available slot, publishes its owner and route index, and
retains that slot's existing count and points. Exhaustion invokes DebugMenu with
the original message at `8001293c` and opaque menu data at `800836c0`; neither
data object is copied into C. Existing positive route indices are unchecked.

Counts below eight, including negative values, enter the append. All four input
words are loaded before their point copy is stored. The action and wait stores
each reread the signed count, followed by the final halfword increment. Count -1
can place the copied fourth word over owner/count; the subsequent action/wait
stores then use that newly written count. If it remains -1, the wait store itself
overwrites owner/count before the increment. The source and fixtures preserve
these aliasing effects instead of resetting, clamping or caching the count.

`tools/check_actor_placement_edit.py` reuses the guarded-memory, preserved-register
and bounded SDK/GTE fixtures. All 602 cases and sixteen carried insertion/append/
clear/thinking/query operations agree across retail, rebuilt and independently
linked C, including the existing first-free and route-clear helpers. Cases cover
every first-free position, exhaustion, low-halfword truncation, neighboring
unchecked indices/routes, negative/full counts, overlapping position copies,
header/output aliases, strict limits/ties, squared overflow and callback-time
state changes. The distance expectation invokes an independent retail SDK machine
on independently calculated wrapped sums; it does not replace the SDK table with
mathematical square root. Complete owned records, routes, camera/position data,
outputs and guards, exact SDK inputs/call order, results and returning ABI agree.
The error menu is supplied; slot searches and SDK arithmetic execute normally.

`check_actor_placement_lifecycle.py` adds a restart traversal with supplied reset/
collision callbacks and final-timer mutations, then runs the new C body through
actual actor/model creation, reset, patrol allocation/free and collision code.
Its 254 policy/lifecycle cases and sixteen actual carried steps pass, including
collision enabling in placement order, registry swaps, final timer clearing and
the existing no-free-reset patrol retention. All checks remain isolated state/
instruction evidence, without editor UI, hardware interaction or ordinary play.

## Retained actor-layout import/export (2026-11-16)

`ImportActorLayout` at `8003999c`/732 and `ExportActorLayout` at `80039c78`/468
are reconstructed from their complete JP GAME.EXE instructions and match as two
readable C units. They reuse the verified MissionActorLayout, ActorPlacement,
ActorRoute and Actor types, neighboring lifetime routines, and the game data
module's MapActorKinds table. T1 `src/main.exe/HUMAN.C` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was checked for related layout code;
no corresponding T1 body is asserted or imported. Existing T2
`nonmatching/game.exe/mission_actors.c`, `tools/check_mission_actors.py` and the
placement/lifecycle fixtures supply verified local context and reusable checks.
The PC sibling was consulted read-only at
`3d4063e1f08cfbcb322d345c9a2a439543a39e6d`; no new sibling implementation or
private decompiler body is imported.

The names describe retained utilities. Scanning aligned words in all thirteen
verified images finds no direct JAL patterns or exact address words for either
entry. Indirect/runtime-generated calls remain possible; this does not establish
unreachability or ordinary mission/editor participation.

Import removes placed actors before reading the input. It saves the first
sixteen bytes locally, copies forty placements and twenty routes in order, and
passes the original input pointer to vfree. It captures PlayerActor for the
coordinate, yaw, state, velocity and health assignments, while later pad/weapon/
motion/camera operations reread the player global. Position-pointer reads remain
live between axis stores. The start vector's fourth word supplies the low
halfword of yaw. The 26-byte pad is cleared, weapon mode one and motion zero are
selected, then the camera is initialized. Player home is untouched.

Each of forty slots is marked absent before scanning the current map/character's
signed kind list, including slots already absent. Map and character are reloaded
for each slot. The scan stops at -1 or the first equal kind and has no sixteen-
entry bound. Accepted slots call CreatePlacedActor with thinking disabled,
followed by SetActorCollision(0), without checking the returned actor. Imported
route owners/counts remain as copied; the separate mission loader's owner-relink
pass is absent. The meaningful local actor pointer preserves the cached-object/
live-global distinction and produces retail's exact register choices and frame.

Export compares its signed capacity against 3,616. Smaller capacities format the
disc-owned error at `8001290c` into the buffer at `800c3c58` and call SystemOut;
no output copy follows if that boundary returns. Successful exports copy the
sixteen-byte home vector from Actors[0], then all placements and routes. They do
not use PlayerActor or the live position. Buffer alignment, ordered sixteen-byte
copy chunks and overlapping-copy behavior agree with the pinned original build.
The source introduces no padding, register pins or instruction patches.

`tools/check_actor_layout.py` reuses the existing guarded-state/ABI machine,
allocator model, mission-layout generator and volume reader. Its 181 policy
cases cover signed capacity edges, unaligned export/home addresses, overlapping
input/output, all/first/last/empty placement sets, signed kind/map/character
indices, scans beyond sixteen entries, aliased player position pointers, eight
callback-time changes and a null placement return. Two unterminated scans stop
before their twenty-fourth read; they claim neither termination nor returned ABI.
Complete owned memory/guards, boundary-state digests, ordered arguments and kind
read addresses agree across retail, rebuilt and independently linked new C.
Formatting, memset and vfree execute; actor/camera and error boundaries are
supplied in these policy cases. Import input alignment is required by its initial
word loads; unaligned import faults are not modeled.

All 56 existing JP layout files are checked with the retail kind table for all
three characters, adding 168 imports. Eight files are 3,616 bytes and forty-eight
are 7,000 bytes. The fixture owns and frees each complete file allocation while
the importer consumes only its first 3,616 bytes; the tail remains unchanged.
These are layout-data checks with actor callbacks supplied, not recorded play.

Two carried lifecycles add fourteen steps using the existing actor/model/patrol/
collision/allocator bodies: player and old-actor creation, export, import with
replacement/filtering, a second export and full placed-actor removal. They cover
both ready-motion availability paths. The player allocation and home survive,
registry indices and route headers agree, input is released before camera reset
and recreation, and final allocations return to the player's original ownership
set. Camera reset and the existing terminal equip boundary are supplied in these
integration runs. No UI, displayed camera result or ordinary-play claim follows.

## Item consumption match and wrapped clamp draft (2026-11-16)

The existing complete ConsumeActorItem draft at `80051aec`/140 now matches in
`src/game.exe/item_consume.c`. An integer inventory index and a separately typed
byte item identifier preserve the original load/copy/register allocation. The
index drives the high-bit rejection and unchecked inventory lookup; the item byte
decides whether to decrement grapple stock. This resolves the earlier five-word
difference without extra assembly, fixed registers or exceptional compiler flags.
Active selection is still reread after a successful decrement, item zero retains
its quantity, and missing quantity sounds only for PlayerActor. Markers with bit
0x80 bypass inventory and sound. No index below 128 is newly rejected.

The existing `check_actor_item_start.py` now compares retail, the exact rebuilt
image and independently linked matching consumption C as three separate machines.
All 3,072 owned consumption/refund and 1,764 item-entry cases pass. The saved JP
oracle again passes all 5,080 consumption and 20,320 item-entry records. Replay
now compares every machine's complete guarded state and ordered calls rather
than only the first two. Real motion/overlay selection executes; the existing
tangent, contact and sound boundaries remain supplied. This does not add
ordinary-play evidence.

The private input is unchanged:
`../tenchu-shinobi-gaisen-pc/private/tenchu2-campaign-20261108/jp-item-entry-oracle.jsonl`,
SHA-256 `1887fe0135eb279ff1a537472f03b8a66d6ed3f42a12c5513fe3fe55fb025a7a`.
The PC repository is read-only at `3d4063e1f08cfbcb322d345c9a2a439543a39e6d`.
Existing local actor/item types and the earlier recovered draft provide the
implementation context; retail instructions remain the matching authority.

`nonmatching/game.exe/clamp_int.c` recovers the complete nine-instruction helper
at `8002f604`/36, already bound as ClampInt by the engine's geometry header.
Its 39 direct GAME.EXE call sites include particle colors, screen effects, grapple
ropes and arrow recoil. Both bounds are tested through signed interpretations of
wrapped 32-bit subtraction, with the lower bound checked first. Equal/reversed
bounds and overflow therefore differ from mathematical min/max. For example,
`ClampInt(-512, 512, 2147483647)` returns -512. The draft explicitly preserves
the wrapped subtraction and does not substitute a conventional clamp.

The draft emits forty bytes against retail's thirty-six, with different result
register/branch layout, and is excluded from matching coverage. Simpler nested
conditionals produce thirty-two bytes; early-return forms produce forty-four.
Neither extra instructions nor special flags are introduced to force the extent.
T1 game sources at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` were searched for a
corresponding range helper; no T1 body is asserted or imported.

The existing geometry checker adds 2,752 clamp cases: every triple drawn from
twelve signed boundary values and 1,024 deterministic full-word triples. Retail,
rebuilt and independently linked draft results agree with wrapped arithmetic.
Saved registers/SP/GP are preserved, and a write observer verifies the leaf
routine performs no memory writes. Existing length, cosine, movement, direction
and distance/direction checks also pass. This is isolated arithmetic/ABI evidence;
the draft is not substituted into the full game's callers or exact build.

## Paired model resources and face blend mode (2026-11-16)

`FreeOwnedModelPair` at `8005087c`/148 and `SetModelFaceBlendMode3` at
`80050910`/172 now match as separate readable C units. Their complete retail
instructions, existing 180-byte one-part ModelInstance, 32-byte ModelHeader,
28-byte ModelFace and adjacent remnant constructor/cleanup supply the evidence.
The texture-page blend field is independently represented by the existing
GetTPage encoding in `include/gpu_packets.h`. T1 `src/main.exe/3DCTRL.C`,
`WORLD.C` and `model.h` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` were
consulted read-only as related model context; no equivalent T1 body or debug
symbol identity is asserted or imported. No private decompiler body is used.

The names are descriptive. Aligned JAL/address-word scans of all thirteen
verified images find no references to either entry, as with the earlier
GAME.EXE-only inventory. Indirect/runtime-generated references remain possible.
Neither ordinary mission participation nor an editor caller is inferred.

The cleanup guards only the outer pointer. It frees the first model's faces,
first-part vertices and header, then the same three fields of the model at byte
offset 180, and finally the outer allocation. Every resource argument reloads
its header pointer after earlier frees. It neither calls FreeModelInstance nor
traverses additional parts. Nested null headers remain unchecked; null payloads
and repeated resource pointers are passed through to vfree. The original
24-byte frame matches without compiler exceptions or added storage.

The blend helper traverses a signed-short face count using a signed-short index.
The low halfword of its mode selects texture-page blend mode three (OR 0x60)
or zero (AND ~0x60). Other texture-page bits survive; the routine does not change
polygon enable flags. Model/header/face pointers and the count remain live across
iterations. A face write aliasing a header or count can redirect later writes or
change the number of iterations. The leaf body matches all 172 bytes.

`tools/check_map_object_remnant.py` extends the existing owned-memory, allocator,
model and preserved-register fixtures. Both new units are linked independently
alongside the existing remnant C on a third machine. All earlier 71 complete
remnant resource cases still pass, including actual construction, breaking
handoffs, resource allocation and release.

Twenty-three new paired cleanup cases verify the full guarded heap and release
order through actual allocator frees. They cover the null outer pointer, null
face payload, repeated payloads, a shared header and eighteen per-free changes
to the first/second header or vertices pointer. An independent already-verified
allocator instance supplies expected component heap transitions. Ordinary
cleanup coalesces the whole allocation; alias cases retain precisely the
original ownership consequences rather than assuming every allocation is freed.

Sixty face-loop cases cover all 65,536 texture-page words in both modes, using
two 32,767-face batches and a final two-face batch per mode. Additional cases
exercise negative/zero counts, short-mode truncation, unchanged fields/guards,
and aliases to the face-count, face-array pointer and model-header pointer.
The count alias grows a one-face traversal to 97 in mode three or ends a
96-face traversal after its first write in mode zero. Complete state and ABI
agree across retail, rebuilt and independent C. No GPU pixels, scene rendering
or ordinary play are established by these CPU/resource checks.


## Retained healing-rice placement and world-space line (2026-11-16)

PlaceActorHealingRice at `80059304`/460, ActivateItemPickup at `800594d0`/12
and DrawWorldLine at `80047438`/268 now match in two readable C units. Evidence
comes from their full JP instructions, the existing ItemSlot/ItemObject/model
layouts, adjacent item constructors, item-resource model ordering and the
already recovered rain projection/drawing path. Kind 15 loads `nigiri` through
InitMissionItems. T1 `src/main.exe/ITEM.C` (including ReqItemDrop), `item.h`
and `EFFECT.C` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` were consulted
read-only; no equivalent T1 body or debug-symbol identity is asserted or
imported. Both original frames (32 and 88 bytes) match without padding,
compiler-only locals, special flags or instruction edits.

Names are descriptive. An aligned JAL/address-word scan of all thirteen
verified images finds no reference to the rice constructor. The handler has
one address-word reference at `80083f48`, which is ItemHandlers[19]. It switches
to handler 24, whose table entry is ControlItemPickup at `8005baa0`. The line
helper has a direct JAL at `800d32dc` in game/event.bin, loaded at `800d0610`;
the preceding instructions pass the same position pointer in both first and
second arguments. This proves a static caller and zero-length segment use,
not execution during a particular mission. Runtime-generated/indirect callers
of the rice constructor remain unresolved.

The rice constructor allocates/registers kind 15 with handler 19, obtains model
part 11's world point, then computes unit movement using the actor's current
yaw. The world-point result remains live across movement. It copies the identity
matrix and all four world-point words, including the word beyond the matrix's
three translation components. It rereads yaw, stores owner/state and queries
terrain at X/Z plus `(velocity >> 2) + (velocity >> 4)`, mode one. Missing
terrain or material bit 0x200 triggers a second query at the current unshifted
position. That fallback result is accepted even when missing. If the first
probe succeeds on dry terrain, live velocity displaces the live X/Z position.
The resulting height is stored in
both floor_height and Y, and the returned pointer is the slot payload. There is
no allocation-null guard, inventory refund, collider allocation or extra
initialization. ActivateItemPickup writes only the handler halfword.

`tools/check_healing_rice.py` reuses the existing item-pool, motion-reply,
owned-memory and preserved-register fixtures. Retail, exact rebuilt and
independently linked C pass 152 placement/mutation cases, including signed
coordinate limits, full yaw boundaries, first/second missing or wet terrain,
changes to the model and yaw pointers, mutation of the shared world point
across movement, and live velocity/position changes at terrain calls. The
ordinary 128 placement cases also execute the activation handler and verify
that all other guarded bytes survive. Ninety-eight carried steps create and
activate 34 records, recycle the four oldest after reaching the 30-slot limit,
and release all 30 remaining records. Real pool allocation/list clearing and scalar
SDK movement execute; world attachment and terrain are supplied. The original
zero collider field and its recycling consequences are retained, without
claiming the constructor registers a collider or validates later pickup play.

The line helper sets only the three origin components to zero, narrows each
endpoint difference to a signed halfword, copies both complete packed-color
words and establishes the transform at the start point. RotTransPers3 receives
origin/delta/origin and separate XY outputs, with null perspective/flag outputs.
Depth is the signed result shifted right by two. Zero is rejected, but negative
depths can pass the signed ModelDepthLimit comparison. Only the second projected
point is culled, at inclusive absolute limits 192/152. The first point may be
outside the screen. DrawGouraudLine receives blend five and that shifted depth.

`tools/check_effect_geometry.py` adds 327 checks using the existing transform,
geometry and ABI fixtures, plus an independently linked source machine. They
cover signed coordinate narrowing and overlapping/same endpoint pointers,
zero/negative/threshold depths, both inclusive screen edges, arbitrary full
color words and depth-limit changes during projection. All 778 previous geometry
cases still pass. Actual transform setup executes; projection replies and final
line submission remain explicit boundaries. Neither rendered pixels nor
ordinary-play behavior is inferred from these CPU checks.


## Item rotation variant and projectile collision wrappers (2026-11-16)

DrawItemYXZ `8005b53c`/288, SpawnPoisonArrow `8005c27c`/68,
SpawnNonWeaponArrow `8005c2c0`/68 and SpawnPoisonSpearTrap `8005caac`/68
match in three readable C units. Their original instructions, the existing
DrawItem, model-coordinate updates, arrow/spear constructors and damage
controller provide the primary evidence. Every body matches on the first
compile, including the original 32-byte drawing frame and 24-byte wrapper
frames. No compiler-only storage, instruction adjustment or extra build option
is used.

T1 `src/main.exe/ITEM.C` (ReqItemArrow) at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` and PC
`crates/tenchu-core/src/tenchu2/items/arrow.rs` at
`63a49603febffd9fe612a92c665e41f587393258` were consulted read-only for arrow
context. The PC constructor and register path confirm the existing ordinary/fire
arrow distinctions; they do not supply these retained wrappers. No T1 debug
identity, equivalent T1 body or private decompiler output is asserted/imported.
Aligned JAL/address-word scans of all thirteen verified images find no references
to the four new entries. The names describe proven operations; ordinary mission
use and runtime-generated/indirect callers remain unresolved.

DrawItemYXZ copies the slot's eight-byte model rotation into the selected model's
first part, then the 88-byte item part into its root. The latter copy reads and
writes five 16-byte chunks followed by eight bytes. It clears the live selected
root's flag, updates the live selected first part with UpdateModelPart/YXZ,
sets ModelDrawMode to one and submits the model selected after that update.
The return value is zero. Apart from calling UpdateModelPart rather than
UpdateModelPartZYX, its instructions match the neighboring DrawItem path.
Repeated item/table reads remain necessary: a model copy can overwrite the
slot's item identifier, and a callback can change the table before submission.

`tools/check_item_motion.py` now independently links both drawing paths and
executes the appropriate real SDK rotation routine in each. All 412 prior motion
cases pass. Each drawing path passes 28 cases: twenty item/rotation combinations,
four mutations at coordinate update/submission and four overlapping-model/slot
layouts. The latter include a forward-overlapping root copy, a root copy that
changes the item identifier, and the initial rotation copy changing that
identifier before root selection. Full owned records/guards, call order, return
value and preserved registers agree across retail, rebuilt and independent C.
Final model submission remains a supplied boundary.

Both arrow wrappers pass their original position/direction pointers to SpawnArrow;
the spear wrapper calls SpawnSpearTrap. They preserve the returned object pointer,
sign-extend its part.rotation.pad collider index, and replace the selected
collision record's flags. They add no null/index checks. The poison variants
write 0x505a: low type 26 reaches the poison/knockdown branch of the already
recovered ControlCurrentActorDamage. The other arrow wrapper writes 0x1056,
retaining object/type-22/projectile bits while omitting COLLISION_WEAPON (0x4000).
No harmlessness or pickup behavior is inferred from that missing bit. Flag
replacement occurs even when SpawnArrow selected its fire-arrow model and
handler through the INT_MIN direction-pad sentinel.

`tools/check_arrows.py` and `tools/check_spear_traps.py` reuse the existing
launch models, item/collision ownership, SDK math, bounded GTE and ABI fixtures.
Their independent source machines link both wrappers and the complete existing
constructors. Sixty arrow-variant cases and thirty spear-variant cases cover
vertical, zero, ordinary and signed-edge directions; negative/large distances;
the fire sentinel; six position/direction alias layouts; and signed collider
indices -1, 0, 1 and 63 injected immediately after constructor return. The latter
seed destination flags with 0xffff and verify replacement rather than merging.
All guarded state, including allocation/list contents, collision fields,
direction changes and RNG, agrees. These variant cases return normally; existing
base tests retain eight arrow and three spear SDK exceptions at matching stops.

All earlier arrow checks (42 launches, 111 controllers, nine embedded updates
and 532 carried lifecycle/recycling steps) and spear checks (28 launches,
151 controllers and 117 carried steps) also pass. No private replay was rerun
for these unreferenced entry points. The tests prove bounded CPU/resource
behavior; they do not establish ordinary-play participation or rendered pixels.


## Matching grenade, smoke-bomb and sleeping-bomb controllers (2026-11-16)

`src/game.exe/grenade_control.c`, `smoke_bomb_control.c` and
`sleeping_bomb_control.c` now replace their complete retail spans at
`80055d90`/800, `80057870`/656 and `80059f40`/712. These are the previously
behavior-checked drafts documented above, promoted without new imported code.
Their earlier PC/private analysis provenance and descriptive names remain
unchanged. Each bounce halves state, assigns gravity sixteen, halves horizontal
X and Z, then negates the arithmetic right shift of vertical Y. Moving the Z
assignment before Y makes the pinned default compiler reproduce the original
three-instruction gravity/load schedule. Every byte of all three bodies matches;
there is no exceptional flag, unused storage or instruction patch.

The existing explosive, smoke and sleeping-bomb fixtures now independently link
the matching source paths. Grenade coverage is 75 launches (twelve matching SDK
exceptions), 591 controllers and fourteen carried steps. Smoke coverage is
167 launches (two exceptions), 507 controllers and 252 carried steps. Sleeping
bomb coverage is 77 launches (fourteen exceptions), 432 controllers and 312
carried steps. Their complete guarded state, callback order, return/ABI and RNG
checks pass against retail, the exact rebuilt image and separately linked C.

All existing JP records were replayed again: 1,005 grenade, 1,007 mine and 925
smoke rows from `jp-explosive-oracle.jsonl` (SHA-256
`521876b4941f4d00162804cf2c0c7da8764f7afca1a693f6a261a0d515d1ab7b`), and
1,600 rows from `jp-sleep-bomb-oracle.jsonl` (SHA-256
`87f283f29d67b7cc0118f12a2221261343fada77381759355a33b860b9b95916`).
These inputs remain under the PC repository's private
`tenchu2-campaign-20261108` directory and are not copied into Git. Actual user
MCD terrain, ballistic motion, allocation/collision ownership, contact iteration,
alert and SDK arithmetic execute within the existing fixtures. World attachments,
final effects/drawing/audio and fuse particle submission remain the same bounded
callbacks documented above. Passing these records establishes instruction/state
agreement, not ordinary-play capture/replay or rendered effects.


## Complete file-pack loader, ownership and JP CAB resources (2026-11-16)

`nonmatching/game.exe/file_pack_load.c` reconstructs LoadFilePack
`8001515c..8001524c` from JP instructions and the earlier ignored
`scratch/file_pack_load-draft.c` candidate. Existing FilePack/VolumeFile layouts,
symbols and `src/game.exe/file_pack.c` supply the already reviewed lookup context.
The source compiles to the correct 240-byte length. Its only eight differing
words are stack adjustment/save/restore offsets: C needs 32 bytes, while retail
reserves 112 without observable accesses in the extra eighty-byte interval.
No dummy storage, register pin, special compiler flag or instruction patch is
introduced, and the draft replaces no original text.

Only a null name frees the currently published pack. Every call then clears the
pointer, including named replacement, missing/too-large files and the -1 sentinel;
those cases do not free the previous allocation or reset FilePackSize. Any nonzero
short FileExists result reaches the capacity gate. That gate compares the live
unsigned DiscFile size against vsize(NULL) minus 0x4000 with word wrap, so a small
or inactive heap can underflow the reserve calculation. Loading samples the size
again and installs the returned buffer without an extra null guard.

The initial signed entry count is read before publishing the new pointer and
size. Later loop bounds reload the count. Each entry's pointer word receives the
cached pack base plus four with wrapped arithmetic, preserving its two hash words.
There is no relocation marker: another load of an already relocated buffer adds
the base again. Return reloads the published pointer and sign-extends its leading
halfword. The two controlled aliases with the global pointer record verify the
pre-publication count, loop reload and final pointer reload rather than assuming
disjoint records. Eight GAME.EXE JAL sites call the routine; game/event.bin also
calls it at `800d1d70` (the module's reviewed load address is `800d0610`).

`tools/check_file_pack_load.py` reuses the existing instruction machine,
ExpectedBackground allocator model, owned-buffer/guard checks and `disc.py` volume
reader. It independently links both this loader and the matching packed lookup.
Sixty-six policy/alias cases cover null/sentinel/unknown/interior ownership,
existence-result narrowing, both sides of the reserve gate and unsigned underflow,
negative/zero/positive counts, short returns, wrapped offsets and live metadata
changes. Eighteen carried operations exercise actual allocation, replacement,
forgetting, three named lookups per loaded pack, release, repeated release and
repeated relocation. Complete guarded state, ordered boundary-state digests and
returning ABI agree on retail, rebuilt and independent C. Actual allocator code
executes; file existence/data acquisition are explicit supplied boundaries.

The user JP VOLUME.DAT contributes all 302 files from the hashed directories
`o:\cdimage\game\cab\game` and `o:\cdimage\game\cab\map` (105 and 197
files). Each complete original payload is allocated, installed, relocated and
released on all three instruction builds. These are full buffers, including
unmodified embedded resources and trailing bytes, rather than generated pack
headers. The checks use the established volume index without extracting or
committing those assets. They establish CPU/ownership behavior, not CD transport,
streaming timing or ordinary-play capture/replay. No new T1 body, private
decompiler export or PC runtime architecture is imported.


## Retained actor-placement menu helpers (2026-11-16)

`src/game.exe/actor_placement_menu.c` recovers FormatActorRoute
`8003a044..8003a1a8` and SetActorPlacementMenuText `8003a1a8..8003a28c`
from the JP instructions, existing ActorPlacement/ActorRoute/ActorDefinition
layouts and their actual label/format data. Both descriptive names are new;
there is no T2 symbol or inferred T1 identity. The full 584 text bytes and
twenty-byte compiler-generated action-pointer array at `8001294c` match.
Neither body has an aligned JAL or address-word reference in the thirteen
images. This scan does not rule out computed calls or establish UI reachability.

The route formatter retains the -1 placement sentinel, signed unchecked route
index, live signed count, unbounded sprintf into 64-byte rows, coordinate division
by 1000 toward zero and unchecked action selection. The point counter and output
row have different numbering; retaining both meaningful values reproduces the
original schedule. It does not clamp the count to eight or clear unused rows.
The menu-label helper scans 24-byte actor definitions without a terminal-kind
guard. It caches the matched model-name pointer before the separator store,
then replaces only six text pointers. The four thinking nibbles are reloaded
between stores and index the independent label tables without bounds checks.
The last nibble uses the original signed-halfword load before masking.

`include/debug_menu.h` establishes the shared value/text entry from the separate
DebugMenu body at `80014af0`: rendering reads +4 and confirmation returns +0.
The route-exhaustion array at `800836c0` has a -1 value/text pair followed by a
zero pair. Declaring an array, rather than a single eight-byte object, also
preserves its absolute addressing under the original small-data compiler rules.
Existing SystemOut and AppendActorRoutePoint now share this declaration.

`tools/check_actor_placement_menu.py` reuses ThinkingMachine, owned buffers,
full-state comparison, boundary-state digests and the existing bounded-scan
exception. It runs the actual SDK sprintf and independently links the complete
two-function source and its pointer table. The 306 route cases cover signed
coordinate edges, -1/negative/out-of-range placement and route indices, negative
and excessive counts, all five actions, callback-time count/coordinate/string
changes and aliased destinations. The 407 label cases cover every nibble value,
mixed words, signed definition kinds and first/middle/last matches, cached name
loads, output/placement/definition/table overlap, and a missing definition whose
scan passes -1 before stopping at the owned boundary. Entire owned regions,
guards, ordered formatting arguments/state and returning ABI agree on retail,
rebuilt and independent C. No format, label or other game asset is committed.
These checks do not validate rendering or ordinary play, and import no additional
T1 implementation, PC architecture or private capture.


## Complete debug-menu body and boundary (2026-11-16)

`nonmatching/game.exe/debug_menu.c` reconstructs `80014af0..80014ee4` from
the JP instruction body previously merged into SystemOut by spim. Direct calls
at `80014ae0` (SystemOut) and `80039f6c` (route exhaustion), the distinct prologue
and returning epilogue establish its separate 1,012-byte boundary. It has no
outside branch into its interior in the GAME.EXE inventory. The shared entry
layout and existing renderer/pad declarations are reused; no T1 identity or
additional implementation is imported. The draft emits 1,064 bytes with a
64-byte frame and unresolved register/control-flow differences. It replaces
no disc text. The reference table now records reviewed identity/boundary evidence
separately from the exact source spans in config/units.json.

The routine loads/opens the SDK font, clears the background channels, scans
text-terminated entries and finds the first matching eight-byte title. A cached
selection is clamped only at the upper bound; empty lists retain selection -1,
and negative cached values are not repaired. Scrolling starts ten rows above
the selection and renders at most twenty entries, with a live continuation test.
Direction input is accepted only when the full narrowed button word equals
one direction. Page steps use twenty rows. The original repeat delay survives
changes between held buttons, and confirm/cancel require their exact button
words rather than accepting combinations. The drain loop waits for a zero
short pad result, calling VSync only for nonzero samples.

Cache lookup is repeated after release, so title/cache mutations during display
remain visible. Replacement uses the current unchecked signed cursor before
advancing it by signed modulo eight. Eight-byte strncpy can leave a full-width
title unterminated; the subsequent selected-row store remains ordered after
the copy. The final presentation precedes the selected value load. The draft
keeps last-index arithmetic inside the entries branch, avoiding an uninitialized
local read in the null-entry path; retail decrements an otherwise unused saved
register there. No unused storage, register pin or compiler flag is added to
reproduce that unobservable operation.

`tools/check_debug_menu.py` reuses ThinkingMachine, the bounded instruction
runner, owned-state helpers and boundary-state digests. It passes 278 transition,
cache and alias cases plus twenty carried menu visits on retail, rebuilt and
the separately linked full draft. Actual SDK strncmp/strncpy execute, including
forward-overlapping title copies and zero fill. Cases cover null/empty menus,
negative cached rows and wrapped extreme indices, all rendering/page limits,
all eight cache slots, title-prefix collisions and unchecked cursor wrapping,
short input narrowing, repeat thresholds and button changes, combined confirm/
cancel words, release waits, and live changes during print/presentation/string
callbacks. All text arguments, ordered boundary-state digests, complete guarded
state and returning ABI agree. Font printing, frame presentation, pad samples
and VSync are supplied boundaries; no font pixels, timing or ordinary play is
claimed. Game strings, captures and other asset bytes remain outside Git.


## Matching complete mission map loader (2026-11-16)

`src/game.exe/map_load.c` now replaces the full 2,920-byte span
`800482f4..80048e5c`; it is the previously documented complete mission loader
moved from nonmatching after resolving its last three instruction words.
`MapLayoutHeader` in `include/map_model.h` names the existing six signed
halfwords: three origins followed by three dimensions. Loading those fields
through the typed header pointer reproduces retail's ordering of the Y/Z
dimension loads and header-record subtraction. It introduces no extra storage
or operations. Cell presence still comes from the first halfword of each
four-byte record following the twelve-byte header, and the allocation size,
rather than the dimension product, determines the signed cell count.

The established JP instruction/decompiler provenance above remains the source
for the algorithm and header widths. No new T1 implementation or external asset
is imported. T1 `src/main.exe/MOTION.C` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` and the PC T2
`crates/tenchu-core/src/tenchu2/control/hurt.rs` at
`63a49603febffd9fe612a92c665e41f587393258` were also consulted read-only during
the parallel hurt-controller review. Their algorithm comparison supplies no
reason to change T2's recovered behavior, and that draft remains unchanged.

`tools/check_map_loading.py` now compiles the matching source path. Its thirty
existing full initialization/cache cases pass original instructions, the exact
rebuilt image and independently linked C. Full owned cache/page-owner/model/
color/file-buffer/path state, guards, boundary order and ABI agree, including
sequence changes during pack load and distance changes during object setup.
String formatting, color conversion, model/coordinate construction, actual
cache/release bodies and streaming reset execute. File acquisition, model heap
acquisition/free and object initialization retain their existing supplied
boundaries. These checks establish instruction/state behavior, not disc timing,
active streaming, rendered output or ordinary play. All thirteen full-image
comparisons remain exact under the unchanged pinned compiler profile.


## Event module and story spline tangent setup (2026-11-16)

The authoritative `game/event.bin` is the user's imported JP volume member,
SHA-256 `2e53ea10431b94e7a9c8aa14aa625de4b400e815b121c2dca5885846c25a6b4a`.
The reviewed GAME.EXE LoadModule/RunEventSequence code, the overlay load pointer
at `800128e0` and the direct call to `800d12cc` establish its load/entry addresses
`800d0610`/`800d12cc`. The prefix contains actor names and other data. The complete
instruction scan of `800d1150..800d6ee4` contains no GP write and uses the inherited
GAME.EXE GP `8008e464`; it ends before audio data at `800d6ee4`. The raw module has
no PS-X header. Only the two declared source spans gain C ownership; remaining
text/data/BSS boundaries are not thereby recovered.

`src/game/event.bin/story_spline_control.c` reconstructs the complete bodies at
`800d3f5c`/424 and `800d4104`/432. The read-only PC research exports
`private/tenchu2-campaign-20261108/jp-event/c/{800d3f5c,800d4104}.c` were analysis
seeds; each body and caller was checked against the imported instructions.
At PC revision `63a49603febffd9fe612a92c665e41f587393258`,
`crates/tenchu-assets/src/tenchu2/story.rs` and
`crates/tenchu-core/src/tenchu2/story.rs` corroborate the EVT key layout and
relative-position versus absolute-rotation algorithms. These sources were
consulted read-only; no Rust ownership architecture, asset or generated export
is imported. Names are descriptive recovered names, not debug symbols or
claimed T1 identities. Existing GAME.EXE spline types provide layout context,
but story time occupies the low thirteen bits, with three high flag bits,
unlike the mission motion format.

Position setup is called at `800d204c`, `800d260c`, `800d2ae0`, `800d2b80` and
`800d3cc0`; rotation setup is called at `800d2058`, `800d26e4`, `800d2aec`,
`800d2c00` and `800d39a8`. Neither has an external branch into its interior.
The two routines mask time before choosing neighbors and dividing. Their scales
are full signed words, while the track duration is a signed halfword. Position
uses sums of adjacent relative deltas; rotation uses endpoint differences.
Output writes alternate start/end tangent components and reload source
coordinates between stores, including when key storage overlaps the control.
The unchanged compiler produces every original instruction in both bodies.

`tools/check_story_motion.py` reuses ThinkingMachine, signed division, owned
buffers, guard comparison and returning-ABI checks. It loads GAME.EXE plus the
event module at retail addresses; a third machine redirects the two helpers to
independently linked C in reserved RAM. All 1,754 cases pass, covering masked
flags, boundary neighbors, repeated/reversed times, signed duration, zero
denominators, coordinate/product overflow and overlapping key/control records.
It commits no private asset/capture and makes no interpolation, rendered-scene
or ordinary-play claim. The existing JP story-motion records remain the next
replay source as the interpolation bodies are recovered.

The separate provisional event inventory contains 39 entries over 23,956 text
bytes, with two reviewed boundaries and no range gaps/extent conflicts. Its
86 call targets without local entries all lie outside module text. Forty-six
data-pointer targets remain unreviewed for internal labels. The generic
inventory tool preserves GAME.EXE defaults and hashes the selected reference
metadata; a headerless-module regression verifies mapping, external calls and
data-pointer evidence separately. Counts are not a complete function audit.


## Complete story position/rotation interpolation and saved motion replay (2026-11-16)

`src/game/event.bin/story_rotation.c` and `story_position.c` reconstruct
`800d38d0..800d3be8` and `800d3be8..800d3f5c`. Their private JP exports at
`private/tenchu2-campaign-20261108/jp-event/c/{800d38d0,800d3be8}.c` were checked
against the complete imported instruction bodies and their motion callers.
The same PC revision `63a49603febffd9fe612a92c665e41f587393258` supplies the
read-only story parser/algorithm context already listed above. Existing
`src/game.exe/motion.c` supplies the reviewed shared spline-control layout;
`src/game.exe/spline_evaluate.s` is the actual shared evaluator at `8002f628`.
No new T1 identity, private generated source or asset is imported.

The routines search backward then forward only when the cached interval does
not contain the requested short frame. They publish the new key before calling
the tangent helper and forward their fourth argument into the helper's second
argument, even though the helper does not consume it. The recorded signatures
now retain that ABI. Time masks, signed duration comparisons and unchecked
scans are unchanged. Both choose spline evaluation only when the next key's
linear flag is clear and the signed interval is strictly below 64. The basis
index narrows to short, and a zero interval uses index zero.

Position saves the complete eight-byte first key with the compiler's original
unaligned copies, clears its coordinates in Z/Y/X order, evaluates into a local
short vector, restores the key and shifts the resulting components by the
two-bit scale. Its linear path scales the numerator before signed division;
a zero span uses the next delta directly. It returns before writing when the
requested frame exceeds the control duration. Rotation instead clamps that
frame, interpolates absolute angles and copies the first key on a zero linear
span. Its final end-frame comparison can replace the overrun result with 1.
Both leave the output pad untouched and retain sequential source reloads when
output overlaps keys/control state. All 1,676 new text bytes match without
special compiler options or instruction replacement.

The expanded `tools/check_story_motion.py` combines the existing MotionMachine
bounded MVMVA/pose-publication hook with ThinkingMachine's saved-register/stack/
GP checks. Independent C uses the target-aware `compile_fixture` symbol binding;
the default GAME.EXE path remains exercised by the existing placement checks.
Its 4,320 interpolation cases include carried interval changes in both
directions, high-bit flags, zero spans, 63/64 boundaries, frame narrowing,
overrun results and aliased outputs. Expected guarded state and ordered helper/
evaluation records include the temporary zeroed key. The 1,754 tangent cases
remain passing.

The read-only existing producer
`private/tenchu2-campaign-20261108/story-motion-oracle.py` defines the capture's
layout and scope: it runs actor-motion entry `800d3554`, supplying model-matrix
publication and the bounded spline GTE operation. The saved
`jp-story-motion-oracle.jsonl` contains 6,009 states in 429 animation cases from
145 events, including camera tracks sampled through that same actor caller.
The checker reads the corresponding EVT bytes directly from the user's JP
VOLUME.DAT and event CAB members, using `disc.py` and the existing PC CAB
offset/hash rules. It verifies the module hash before replay and bounds the
animation/control arrays. All saved positions and joint rotations pass on
retail, rebuilt and independently linked C. Complete clip/record/model buffers,
guards, ordered interpolation calls and submitted poses also agree among all
three machines. The retail caller remains unrecovered, matrix publication is
supplied, and these records do not establish rendered scenes, frame scheduling
or ordinary play. No capture, script payload, binary or generated output enters Git.


## Event actor/sprite motion callers and record layout (2026-11-16)

`src/game/event.bin/story_actor_motion.c` recovers the complete `800d3554`/384
and `800d36d4`/192 bodies; `story_sprite_hold.c` recovers `800d38c8`/8.
`nonmatching/game/event.bin/story_sprite_motion.c` retains the complete
`800d3794`/308 body, with three scheduled prologue instructions still different.
All four identities are descriptive names established from their instructions
and the dispatcher at `800d2e6c`: zero sprite flag selects the model pair;
the running gate selects update versus hold. The sprite hold routine has no
instructions other than returning. The private JP exports
`jp-event/c/{800d3554,800d36d4,800d3794,800d2e6c}.c` under the previously listed
PC research directory were read-only analysis seeds, checked against the
imported module. No T1 identity or generated implementation is imported.

The 0x1e8-byte StoryMotion layout is corroborated by the complete loader's
allocation/strides, its field stores, the reset body at `800d29f0` and all four
motion callers. A twenty-one-element control array covers one root and twenty
angle/joint tracks, ending immediately before the union at +0x1c0. The next
five pointers are attached models; +0x1d8 points to the animation header at
the EVT block's +16. The word at +0x1dc is initialized to zero by the loader
but has no assigned meaning here. Model identity, shadow-size and sprite flag
follow. The animation header's +8 word also remains unclassified; its root
pointer is +12 and joint pointers begin at +16. This is a reviewed layout,
not a claim that loader behavior or all module data has been recovered.

The actor update adds the difference between current and previous root samples
to its accumulated position, publishing each component immediately to the
cached first model part. A zero interpolation result copies all four words of
the local VECTOR; the evaluator only wrote its XYZ components, so the fourth
word retains the caller stack contents. Completed/overrun root paths clear
only previous XYZ. The hold routine publishes the saved position and samples
joint rotations without changing the previous root sample. Both reread the
animation pointer and signed part count after each pose publication and keep
the original cached model-parts pointer. Their frame parameter is a word;
conversion to short occurs at the interpolation calls.

The sprite update follows the root accumulation/reset rules, then always reads
the first angle track and converts its Y value using unsigned add/shift and
byte narrowing. It rereads the sprite pointer for each RGB store. Its three
remaining differences are confined to the save/address-setup order at
`800d37a8`, `800d37ac` and `800d37b0`; size 308 and frame size 56 agree. No
dummy local, padding, pinned register or instruction replacement is retained.

The existing story fixture now independently links the actor pair, sprite
hold and complete sprite draft as well as the four exact interpolation/tangent
functions. The added 860 caller cases check root accumulation and wrap,
completion/overrun pad behavior, negative/zero/twenty joint counts, short frame
conversion, held paths and complete owned memory. Publication-time mutations
shrink/grow the joint count, replace its header or model pointer, and change a
later control. Aliased root publication modifies the actor's own fields, and
an aliased sprite writes its own pointer before the later channels reload it.
Ordered interpolation/helper calls, submitted poses and returning ABI agree.
Matrix publication remains the same supplied boundary used by the existing
capture producer, with optional owned-state mutations at that boundary.

All 6,009 existing JP motion records still agree in position, joint rotation,
full clip/actor/model buffers, guards and ordered calls with the recovered
actor caller now executing on the independent-C machine. The 1,754 tangent
and 4,320 interpolation cases remain passing. This strengthens caller-level
motion evidence; it does not establish scene rendering, camera publication,
whole-module playback, frame timing or ordinary play. No assets or captures
are committed. The reviewed event inventory now includes these four boundaries,
counting the sprite draft separately from the seven exact C functions.


## Event camera, retained motion reset and image addressing profile (2026-11-16)

`src/game/event.bin/story_camera.c` recovers `800d2c7c`/496;
`story_reset.c` recovers `800d29f0`/652. Both names are descriptive. The
camera entry is called from the loader and event loop. The retained reset has
no identified incoming call, data pointer or branch in the current inventory;
its recovery does not establish a reachable restart feature. The private
`jp-event/c/800d2c7c.c` export was an analysis seed, checked against all retail
instructions. The reset was read from the imported module's instructions.
The adjacent loader and `800d42b4`/`800d53c4` consumers corroborate the record,
expression/effect cursor and packed facial-state meanings.

The event image now records `small_data_limit: 0`. Its reviewed text contains
no GP accesses, and explicit global address materialization differs from the
main image's small-data convention. GCC/maspsx `-G0`, together with ordinary
source expressions, matches both new complete functions. All seven previously
recovered event functions produce exactly the same bytes under this profile.
This is one image-wide addressing setting used consistently by the build,
matcher and independent fixture compiler; other images retain `-G8`. The
inherited GP value remains `8008e464` for calls into GAME.EXE. Unsupported
limits and GP externs under the zero-limit profile are rejected. There are no
per-function flag overrides, generated instruction replacements, dummy locals
or register pins. The sprite draft still has its original three scheduling
differences and remains outside matching coverage.

`StoryScriptHeader` now exposes the eight picture identifiers, portrait,
attachment, expression and effect offsets, plus the variable animation-offset
tail at +84. The +68 word remains explicitly unclassified. `StoryAnimationBlock`
represents the size/origin prefix before its animation header. Forward-declared
expression/effect types avoid assigning unchecked payload layouts. Facial
state holds packed chosen channels and automatic-animation bytes; the reset
stores 0 and 128 across its thirty-two entries. These layouts also use the
read-only PC sources `crates/tenchu-assets/src/tenchu2/story.rs` and
`story/commands.rs` at the previously recorded revision
`63a49603febffd9fe612a92c665e41f587393258`. They do not assign ownership to all
of the module's data or complete the loader.

Camera motion uses the full-word argument, narrowed at the two interpolator
calls, while its running gate reads the separate global frame and signed
pause halfword. A negative root result leaves both accumulated and previous
position intact; the actor updater's reset behavior must not be substituted.
A zero result copies the full temporary VECTOR, including its untouched pad;
a positive result clears previous XYZ. The angle result independently decides
whether SDK rotation, matrix save/load/restore and direction transformation
execute. View submission is unconditional, including paused/finished paths.
Roll and parent are left untouched.

The SDK PopMatrix body ignores argument registers. The camera nevertheless
passes 1, while the existing fragment initializer passes no argument; the
shared C declaration permits these observed calls. RotTrans receives a zero
flags pointer and its retail body still stores the GTE flag word to address
zero. Neither quirk is removed from the recovered source.

`tools/check_story_camera.py` reuses StoryMotionMachine and the existing camera
GTE transfer/operation model with shared register storage. The retail SDK
RotMatrixYXZ, PushMatrix, SetRotMatrix, SetTransMatrix, RotTrans and PopMatrix
bodies execute. Its scalar matrix expectation follows
`crates/tenchu-core/src/math.rs::Math::rotate_yxz`; the story camera direction
reference is `crates/tenchu-core/src/tenchu2/story.rs::Motion::camera_direction`
in that same PC revision. Trigonometric pairs come from the user's verified
main image. All 816 owned/carried steps pass on retail, rebuilt and independently
linked camera/interpolator/tangent C. They cover all key-flag combinations,
forward/backward frames, separate playback gates, short narrowing, endpoint
clamps/overruns, wrapped positions and matrix-stack depths through nineteen.
Expected matrix bytes, ordered SDK/interpolator calls, full guarded buffers,
returning ABI and shared GTE state agree. The bounded GTE model supplies its
flag register; the low-memory check establishes that the SDK stores that word,
not a complete hardware flag implementation. GsSetRefView2 is the recorded
publication boundary, so this is not view-matrix/rendering or ordinary-play
validation.

`tools/check_story_reset.py` reuses the same owned-state/ABI machinery and
executes the recovered tangent helpers. All 300 cases pass on three placements,
including negative/zero counts, all thirty-two actors and twenty joints,
masked duration flags, relative cursor arithmetic and untouched pad/record
fields. Boundary mutations expose the live actor count, actor-array pointer,
animation header/count/flags and later origin-table pointers. The caller's
cached camera/root data and per-joint reloads are preserved. Its lack of an
identified caller remains explicit.


## Event actor dispatcher and exact sprite motion (2026-11-17)

`src/game/event.bin/story_actors.c` recovers the complete `800d2e6c`/1,768
body as `UpdateStoryActors`. The name is descriptive and its event-loop callers
establish the frame/draw arguments. The existing private
`jp-event/c/800d2e6c.c` was a read-only analysis seed, checked against the full
retail instruction span. Existing T2 model, sprite, terrain and shadow interfaces
supply the verified main-image identities. The PC reference
`crates/tenchu-core/src/tenchu2/story/effects.rs::animate_sprites` and asset
`crates/tenchu-assets/src/tenchu2/story/resources.rs` at
`63a49603febffd9fe612a92c665e41f587393258` corroborate the three sprite resource
identities and color policies. The dispatcher uses the actual low halfword of
GameTick; the PC presentation's tick sequencing is not copied.

The actor count minus one is cached at entry; ModelDrawMode becomes 1 even for
an empty list. Signed short actor/attachment counters and the unchecked count
are retained. Each actor's sprite flag chooses its motion pair, then the live
global frame, script duration and pause halfword choose update versus hold.
Motion executes independently of the draw argument. The visual-null test only
occurs afterward on the draw path; it is not a motion safety check. Actor-array
storage and the visual/type fields are reread after the motion call.

Resource 286 copies FlameSprites[4] and writes 32 into both scale fields.
Resource 287 uses the 128/112/96/112 color cycle; 288 clamps the current red
channel after adding 16, retaining it or subtracting 16 according to tick phase.
RGB stores reread live pointers. Other sprite identities pass the same position
for both DrawWorldLine endpoints with color 0x5f5f7f. Model visuals use the
existing model submission entry. These drawing policies remain gated by draw.

Nonzero shadow size selects bones 8/11 for model identities 32, 33, 73 and 72,
and bones 8/14 otherwise. Both world points are copied before terrain queries;
the query Y is lowered by 500 with the original wrapped arithmetic, while the
stored point Y remains unchanged. Both heights are queried even if the first
is missing. A missing result suppresses the shadow, and successful shadow
submission reads the live signed width. Five attachment slots are then visited
in order, reloading the actor-array pointer and slot after previous submissions.

The source uses a direct identity chain, explicit per-branch sprite submissions
and one short value for the phase/color and later attachment index. Together
with the held-first playback condition, these ordinary source forms reproduce
the complete original schedule and allocation under the established event
profile. No compiler override, dead local or instruction replacement is used.

The sprite updater `800d3794`/308 now matches too. Advancing its real control
pointer after root handling, before angle interpolation, resolves the three
remaining prologue scheduling differences. It is promoted from `nonmatching`
to `src`; its behavior and ABI remain as documented in the earlier caller
recovery. All eleven reviewed event functions now form a contiguous exact C
span from `800d29f0` through the instruction before `800d42b4` (6,340 bytes).

`tools/check_story_actors.py` reuses StoryMotionMachine and the owned-state/ABI
fixture. All 370 bounded cases pass retail, rebuilt and independently linked C:
empty/full actor lists, signed flags, draw/hold gates, all sprite phases and
clamp edges, null visuals, overlapping template copies, sprite-pointer aliases,
both foot layouts, missing heights and ordered attachment submission. Explicit
boundary mutations distinguish the cached actor count from live script/array/
visual/count-independent fields; further mutations during world, terrain and
attachment calls check cached foot selection and live model/width/slot reloads.
The actual main-image clamp executes. World points, terrain results and final
drawing are supplied boundaries, not a claim of scene rendering.

Another 96 cases execute the real recovered model/sprite update/hold pair and
all interpolation/tangent helpers through the dispatcher. They cover root
completion/overrun, short-frame conversion, both draw paths and linear/spline
flags. Full clip/actor/model buffers, guarded globals, ordered calls, submitted
poses and returning ABI agree. Matrix publication retains the existing motion
fixture's supplied boundary. All 1,754 tangent, 4,320 interpolation and 860 caller
cases, plus all 6,009 existing JP motion states, still pass with the exact sprite
source substituted. No new raw-input framework, asset or capture is committed;
ordinary play and complete event playback remain unverified.


## Event resource loader and scene initialization (2026-11-17)

`src/game/event.bin/story_load.c` matches the complete `800d1c78`/3,448
loader as `LoadStoryScript`. `story_scene.c` matches `800d1150`/288 as
`InitStoryScene`, and `story_map.c` matches `800d6e94`/80 as `LookupStoryMap`.
These names describe verified behavior, not recovered debug symbols. The
read-only private `jp-event/c/800d1c78.c`, `800d1150.c` and `800d6e94.c` exports
were analysis seeds; all branches, accesses, calls and full instruction spans
were checked against the verified JP event module. The resource/costume/weapon
and EVT descriptions in the PC repository's
`crates/tenchu-assets/src/tenchu2/story.rs`, `story/resources.rs` and
`story/commands.rs` were consulted at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`. Existing verified main-image file,
model, weapon, save-state, scene and audio interfaces were reused. No T1 story
function identity is asserted; the read-only T1 revision remains
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`.

The loader reads CurrentResource for each path rather than its unused argument.
It loads the texture archive, CAB and EVT in order, optionally replaces the
current map, publishes the first XA descriptor, and initializes cursors, screen
effects, facial ownership and visual caches. Five script offsets are captured
before the audio copy. The source represents this observed metadata lifetime
with named offset locals; it does not force register allocation. The script's
+68 field is now identified as the map-region offset. Its audio record uses the
existing eight-byte XaTrack type. The eight-picture scan at +48 overlaps the
caption offset at +60; a union preserves both views and the full original scan.
It does not truncate the loop to six entries or add a safety check.

Camera and actor track addresses are relocated in place relative to their
animation block. Position origins and previous XYZ are initialized while pad
and unused controls remain untouched. Camera position/angle tangents and frame
zero view setup precede actor acquisition. Signed counts and unchecked allocation
sizes are retained. Non-sprite animation part counts clamp to the model header;
sprites keep their script counts. Tangent initialization reloads live actor,
animation and part-count storage. Attachments are cleared from slot four down
to zero after the joint controls are initialized.

The character branch preserves selected-character/equipment-bit costume
substitutions, negative texture modes, the shared model cache, optional facial
archives and old/new face-owner identities. Shadow size is the wrapped sum of
model X/Z dimensions except identity 75. Resource ranges retain their separate
plain-model, texture-loaded model, sprite and clothing acquisition policies.
Identities 285 and 289 remain null sprite visuals. Clothing instances bypass
the shared cache, while only identities above 290 receive the later texture
remap. Weapons use one-based actor identities and the existing main-image
weapon slot/joint definitions. Portraits stop at a signed negative identity;
pictures retain the eight-slot/negative-sentinel policy. The local caption
palette is submitted at the original VRAM rectangle after resource loading.
All assets and palette bytes remain external disc data.

Scene setup preserves every loading phase, sound/camera/texture/HUD/terrain/map
call, live CurrentResource/CurrentMap reread, and the separate camera/player
pointer clearing points. LookupStoryMap searches the paired table without a
new terminator or missing-entry fallback; its argument and result use signed
halfwords. An unknown resource is not claimed to be safely handled.

The ordinary source forms reproduce all three bodies under the existing event
profile. Metadata locals, separate camera storage, unsigned raw identity plus
signed indexing, the selected-character switch and the source's branch/store
order resolve the initial scheduling differences. There are no special flags,
register pins, artificial locals or instruction replacements.

`tools/check_story_loading.py` reuses StoryMotionMachine, the owned-buffer and
returning-ABI fixtures, the existing EVT/CAB reader and scalar tangent reference.
Its 334 owned loader cases cover all resource categories, three costume routes,
cache reuse, negative/zero/full counts, twenty joints, model count clamping,
face-archive presence and halfword returns, attachment order, picture/caption
overlap, and map truncation. Boundary mutations check live resource/count/model/
actor-array/animation storage and growing or shrinking joint lists. Another
36 cases check signed/duplicate map-table entries, ordered scene phases, live
map/resource changes and the actor-clearing order. Retail, rebuilt and separately
linked loader/setup/map/tangent C agree in full guarded buffers, ordered calls
and returning ABI. String formatting, clears, pointer-bundle relocation and
both tangent bodies execute directly. File/texture/model allocation, model
linking, dimensions, camera view submission and final GPU upload are supplied
boundaries; this does not establish resource-helper internals or rendered scenes.

The same checker reads the 145 event identities from the existing private
`jp-story-motion-oracle.jsonl` and obtains each complete EVT from the user's
verified JP VOLUME.DAT/CAB. All 145 scripts pass through the loader on the three
placements, including the largest 335,048-byte script. This is resource and
track initialization evidence using real script data, not new frame capture or
ordinary-play validation. The existing motion-state replay remains separate.
Module global/data ownership, full event-loop playback and the remaining image
recovery are still open.

## Complete story playback and cleanup (2026-11-17)

`src/game/event.bin/{story_playback,story_cleanup}.c` reconstruct JP
`800d12cc..800d1c78` and `800d1270..800d12cc` from the user's verified event
module and its direct GAME.EXE interfaces. The ignored PC exports
`private/tenchu2-campaign-20261108/jp-event/c/{800d12cc,800d1270}.c` were analysis
seeds. `crates/tenchu-core/src/tenchu2/story/playback.rs`, `story-exit-oracle.py`
and its existing `jp-story-exit-oracle.jsonl` were consulted read-only at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`. No T1 story-function identity is
asserted. The component order of SDK setXY4 follows
`../tenchu-decomp/include/psxsdk/libgpu.h` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`.

The entry name is established by GAME.EXE's verified RunEventSequence wrapper.
Input is signed halfword physical pad state. Disconnection bypasses input
handling without clearing the hold counter. Select+Start increments a signed
short and tests the previous value against 60, returning -3 after VRAM clear.
The two button edges at positive StoryFrame set the same stop flag but only
0x4000 returns 1 and walks past consecutive kind-0x10 campaign records. The
separate initialized local pause flag has no identified writer of a nonzero
value; the source retains its wait/resume branch without claiming live access.

At frame zero, only the low halfword of PlayXaTrack's result controls the
readiness wait. Drawn frames update picture shading, camera, script commands,
presentation and faces before actor drawing, effects, optional map drawing and
collision computation. Picture signed comparisons, narrowed intensity shifts,
byte-derived color arithmetic and postdecrement semantics are preserved. The
camera/commands/presentation/face group uses the existing SetScratchpadStack /
ResetScratchpadStack macros. XA catch-up repeats camera, commands, presentation
stepping and actor motion without drawing or face updates. It uses signed
XaPlaybackOffset / 5, checks the live script duration and increments StoryFrame
once more after the catch-up loop. Both stack-switch groups account for 48
reviewed inline instruction bytes; their address setup is ordinary compiler C.

Exit initialization stops XA volume/read commands and follows signed campaign
links. Intro/movie/end, gameplay subtype and results transitions retain separate
fade/letterbox policies; results use the current map's fade-duration table.
Immediate/default clears allocate 16 KiB, clear all 4,096 words in reverse,
upload both framebuffer rows and wait after each upload. A scoped macro shares
this repeated operation over the actual pixel/rectangle/counter locals. The
source does not add a free, null check or modified allocation policy. SDK
coordinate assignment order and explicit narrow arithmetic resolve scheduling
without compiler-only state, register pins, instruction edits or special flags.
The background's three contiguous color bytes are cleared through their existing
CVECTOR layout. FreeStoryScene restores XA/projection/sound and frees map/effect
state in retail order, rereading CurrentMap across calls and finally clearing
the allocation marker.

`tools/check_story_playback.py` reuses StoryMotionMachine, ThinkingMachine's
returning ABI check, and the established owned buffers. Its 778 schedules cover
XA return-width/wait/timing edges, negative and terminal frames, catch-up through
the script end, picture arithmetic, input edge/held/disconnected cases, reset
hold boundaries, consecutive-story skipping, every transition category and live
state changes at callback boundaries. Ten cleanup cases cover signed map values
and callback changes before each reread. Retail, rebuilt and separately linked
loop/cleanup C agree in returns, ordered calls and complete guarded memory.
Untouched fields, scratchpad guards and restored stack/saved registers are
checked; supplied callees deliberately clobber caller-saved registers. GPU,
resource, input/audio timing and motion/effect helpers remain supplied boundaries.
A retained local pause test uses an explicit fixture stack write, not ordinary
input or an asserted gameplay path.

Optional replay reads the existing 48 exit traces / 576 presented states,
following the original recorder's setup and call boundaries. The original
presentation body executes for this replay; fade state, blend intensities,
processed frame, exit age and letterbox offset match every saved state across
all three placements. Different boundary configurations use separate machines.
No raw recordings, module bytes, assets or generated outputs are added to Git.
This does not establish ordinary play, full event presentation/resource recovery
or complete game source ownership.

## Story commands and presentation (2026-11-17)

`src/game/event.bin/{story_presentation,story_presentation_step}.c` reconstruct
JP `800d4c20..800d53c4` and their two 24-byte compiler switch tables. The complete
command body `800d42b4..800d4c20` is retained separately in
`nonmatching/game/event.bin/story_commands.c`: its 2,412-byte text still differs
in six address-setup instructions at `800d4a8c..800d4aa4`, while its 152-byte
switch table matches. It is not an exact-C unit. All three descriptive names
are established by the already recovered playback loop's calls and verified
module instructions, not debug symbols or an asserted T1 counterpart.

Analysis seeds are the ignored PC exports
`private/tenchu2-campaign-20261108/jp-event/c/{800d42b4,800d4c20,800d52b4}.c`,
read-only at `c3bbf1f12635002f6675aaee298b5d48813cbf2e`. The existing
`story-overlays-oracle.py`, `story-faces-oracle.py` and their
`jp-story-{overlays,faces}-oracle.jsonl` records supply the historical contracts.
Source is independently reconstructed against the user's hash-verified JP
module. Existing PsyQ packet/component macros retain the previously recorded
SDK provenance. No game assets, raw captures or decompiler exports are imported.

Effect records are 28 bytes and advance only on exact frame equality. Their
VECTOR padding word carries command-specific identity/variant/warp phase.
Expression records are eight bytes and advance through `frame + 1`, retaining
signed arithmetic, negative model/owner rejection and the two packed channels.
Expression 13 enables channel animation, 14 disables it and restores its held
texture, 12 ignites the selected actor, and 255 leaves the channel alone. Calls
retain live cursor, archive and channel rereads; no added malformed-script guard
changes the original termination behavior.

The dispatcher retains in-place blood-pool height subtraction, null-pool handling,
four explicit blood emissions, the radial burst's final zero vector, the unused
computed smoke direction, signed color-component packing, one-based portrait and
picture identities, picture durations multiplied by five, caption duration 1
becoming -1, and separate map/background controls. Effect helpers already have
verified GAME.EXE implementations; this fixture supplies their interfaces.

Drawing preserves separate incoming/outgoing fades, the comparison against the
old signed elapsed value, narrowing/wrap behavior and live fade fields after
submission. Tint and framebuffer blend submission stay ordered. Seven portrait
slots use cached byte-age comparisons for sprite colors, live rereads for quad
colors, centered unsigned widths, PS1 DMA links and a following texture-page
packet. The caption counter decrements only on drawn, running frames, with three
separate submissions and live page/width reads. The skipped-frame helper changes
only fades and the same seven portrait ages. Normal array indexing and explicit
byte views recover the instruction sequence without artificial state, register
pins, instruction edits or new compiler flags.

`tools/check_story_commands.py` reuses StoryMotionMachine, returning ABI checks,
owned-buffer helpers and the established verified EVT/CAB reader. It passes
436 command cases and 494 presentation cases on retail, rebuilt and independently
linked C. These cover all command kinds/defaults, signed timing and parameters,
facial channel combinations, pool failure, fade and byte-age endpoints, GPU
packets/ordering-table storage, caption gates and callback changes to cursors,
archives, held channels, fade fields, portrait ages and caption page. Complete
owned buffers and ordered semantic call arguments agree; guards and immutable
fields are checked separately. Supplied callees clobber caller-saved registers.

Optional replay reads six existing overlay traces / 15,508 updates and seven
facial traces / 8,847 updates. The original recorder filters physical-effect
commands from overlay scripts and models picture countdown before command
dispatch; the checker preserves that contract. Facial replay verifies the
recorded actor identities against their JP animation tracks and runs the original
unrecovered facial-animation body alongside each dispatcher placement. RNG state,
held/animated channels and ordered texture/flame events match. These are existing
bounded instruction records, not newly recorded ordinary play or proof of GPU,
effect-construction, facial-texture or full scene integration.

## Story facial cycles, image helpers and actor flames (2026-11-17)

`src/game/event.bin/{story_faces,story_face_image,story_face_texture}.c` recover
the complete adjacent `800d53c4..800d5840` block. `story_flames.c` and
`story_palette_image.c` recover `800d66bc..800d6908`. All five bodies match under
the established event-image profile. Their descriptive names are verified from
retail instructions and callers; none is asserted to be a T2 debug symbol.
The ignored PC exports `private/tenchu2-campaign-20261108/jp-event/c/800d53c4.c`
and `800d56b0.c` were consulted as analysis seeds at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`; the existing face recorder and records
retain the provenance documented above.

The parser/upload interface was compared with the TIM/SDK layouts in
`../tenchu-decomp/src/main.exe/3DCTRL.C` and `src/trial.exe/3DCTRL.C`, read-only
at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`. The T1 upload routines do not prove
the T2 face-patch policy. The new palette helper instead repeats the already
recovered T2 `src/game.exe/item_image.c` algorithm with its own module descriptor;
the neighboring `image_load.c` supplies the same palette arithmetic. Sprite
fields and flame initialization reuse the verified T2 `flame_spawn.c` and
`actor_burn.c`, with module-specific lifetime, joint traversal and live model
reads checked against the retail body.

UpdateStoryFaces scans all 32 archive slots, regardless of pause or script-end
state. It snapshots each animation word, reconstructs two channels, and replaces
that word after both paths. The first channel suppresses animation for held
texture low-nibble 8, schedules random starts by `(StoryFrame >> 3) & 15`, and
tests the signed full-word upload count only at a random start. Its age still
advances when that upload is suppressed. The second channel has separate random
choices, held-texture indexing and restart states, and no such upload cap.
Channel arithmetic is not narrowed after increment; upper-bit carry behavior
is retained. Calls reread archive pointers, actor models and held textures while
retaining the original animation snapshot.

DecodeStoryFaceImage skips an optional palette using a signed arithmetic shift
of the block length. It writes only the palette pointer, pixel coordinates,
dimensions and pixel pointer. Mode and palette geometry remain untouched. A
nonnegative slot adds its rectangle origin with halfword wrap. ApplyStoryFaceTexture
increments the full-word upload counter even for an unmatched model, uses
unshifted coordinates for signed models below 11, and otherwise searches six
signed model entries backward. It uploads only pixels, then masks the live shared
descriptor mode. PrepareStoryPaletteImage executes SDK TIM parsing, conditionally
sets palette high bits only when no nonblack entry already has one, and returns
its separate descriptor without GPU submission.

SpawnStoryActorFlames traverses the live signed model part count. Each allocation
receives four flame frames, a 120-tick lifetime, size 1024, color 128, zero age/
velocity/gravity/spin, depth -16 and the current model's corresponding joint
parent. It retains the unused second argument, live model/count rereads and
original allocation behavior. Ordinary switches, scalar field operations and
shared formats reproduce all five functions without register pins, patched
instructions, artificial state or flag exceptions.

`tools/check_story_faces.py` reuses the existing story/ABI machine, scalar RNG,
owned buffers, sprite payload reference and real effect-pool allocation/registration/
eviction checks. Retail, rebuilt and separately linked C pass 1,721 facial-cycle
cases, 512 image/palette cases, 144 integrated facial ticks and 25 flame cases.
Coverage includes every slot, both cycle families, frame/RNG/upload thresholds,
cached versus live fields, signed and unaligned palette lengths, overlapping
image storage, retained descriptor fields, reversed duplicate slot matches,
counter wrap, upload-time changes, palette edges, zero/negative/full joint
counts, pool eviction and growing/shrinking or replaced models. Full expected
buffers preserve guards and immutable fields; ordered calls and returning ABI
also agree. RNG, SDK TIM parsing and the effect allocator execute directly.
Integrated facial ticks execute animation, slot selection and decoding together;
only final GPU transfer remains supplied.

The existing command checker now independently links UpdateStoryFaces as well.
All 8,847 saved JP facial updates still match their held/animated channels,
ordered texture/flame events and RNG states. The separate 15,508 overlay updates
and 930 command/presentation cases remain passing. Saved-record texture/flame
boundaries stay supplied as required by their original recorder contract;
ordinary play, pixel rendering and full scene/resource integration remain open.

## Story captions and glyphs (2026-11-17)

The six exact bodies at `800d6908..800d6a00` and `800d6c98..800d6e94`
are recovered directly from the hash-checked JP event module. The drawing body
at `800d6a00..800d6c98` is reconstructed in
`nonmatching/game/event.bin/story_caption_draw.c`: all 664 bytes compile, with
29 register/scheduling differences, so it remains outside matching coverage.
The PC checkout at `c3bbf1f12635002f6675aaee298b5d48813cbf2e` supplies read-only
boundary/type leads in `private/tenchu2-campaign-20261108/jp-event/c/800d69*.c`
and `800d6{a,c,d}*.c`; the retail instructions, callers and owned-state checks
establish each implemented behavior. Names are descriptive recovered identities.

T1 at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies read-only BIOS-font and
GPU references in `src/main.exe/SetupTelop.c`, `src/trial.exe/{TELOP.C,
UploadTrialGlyph.c}` and `include/psxsdk/{libapi.h,libgpu.h}`. Their texture
rasterizers differ from T2 and are not imported. T2 main-image `8006f570` is
identified as Krom2RawAdd2 by comparison with T1 TRIAL `80081634`: the 172-byte
bodies differ only in seven jump/call destinations, retaining identical internal
jump positions and the same BIOS-font/conversion call relationships. The event
caller passes an unsigned 16-bit code. This SDK identity is a linkage reference,
not new C coverage.

PrepareStoryCaption packs the current text, then rereads and advances the live
cursor in two-byte steps until the leading byte is below 32, and skips that
whole two-byte terminator. PackStoryCaption toggles the signed page with XOR 1,
clears only that page's signed glyph count, and consumes big-endian code pairs
until a control byte. There is no length clamp or special ASCII path.

GetStoryGlyphPosition uses signed division by the region width divided by four,
with truncation toward zero, remainder-based X and quotient-based Y. It increments
the signed halfword count before storing its output coordinates, then rereads
the live page/count for its return. Output aliases and the divide-by-zero trap
are preserved. UploadStoryGlyph caches that rectangle before DrawSync(0), chooses
Krom2RawAdd2 for codes through 0x989e and the custom table otherwise, expands the
glyph and uploads a 4-word by 16-row rectangle without a trailing sync. Custom
lookup returns the first matching entry or the zero-code sentinel's bitmap;
there is no additional bounds check.

ExpandStoryGlyph consumes 30 bytes of one-bit, MSB-first 16-by-15 font data.
Each source byte becomes four bytes containing pairs of palette indices 0/1;
it clears the final eight texture bytes for row sixteen. Overlapping source and
shared output retain the retail read/write order. Drawing uses signed glyph
counts, packed RGB/blend bits, fixed CLUT (256,480), wrapping UV coordinates,
ordering-table slot zero and forty bytes of work-buffer advancement. It retains
packet padding and the SDK DMA macro's reread of the ordering-table origin.

`tools/check_story_captions.py` reuses the story/returning-ABI machine, guarded
owned-state helpers, signed division and GPU packet-link expectations. Retail,
rebuilt and independently linked C pass 308 glyph lookup/expansion cases,
450 signed/wrapped/aliased placement cases, seven zero-column traps, 388 drawing
cases, 274 upload/packing cases and six carried preparation/three-pass drawing
cycles. Font acquisition, GPU synchronization and uploads are supplied leaves
that clobber caller-saved registers; callback mutations distinguish cached
rectangles from live pages, counts and text cursors. Complete buffers, guards,
returns and call order are checked. The work-base getter/setter executes directly.
These checks establish no font-ROM contents, GPU-rendered pixels, full scene
integration or ordinary-play evidence.

### Event texture, character, prop, sprite, clothing and portrait resources

The user's hash-verified JP `game/event.bin` supplies the authoritative
`800d5840..800d66bc` instructions, path strings and callers. The PC checkout at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e` supplies read-only boundary/type leads
in `private/tenchu2-campaign-20261108/jp-event/c/{800d5840,800d5874,800d5ad4,
800d5e80,800d6178,800d63a8,800d63e4,800d6570}.c`. Function and field names here
are descriptive; there are no T2 debug symbols.

T1 at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` supplies comparison context in
`src/main.exe/CHRANIM.C` and `3DCTRL.C` (`LoadTIMpack`, `LoadTIMpackAndFree`,
`LoadTIM` and `GetTIMInfo`). T1's pack format, palette upload gate and sync
placement differ; those loaders are not imported as T2 algorithms. Existing
verified T2 `pointer_bundle.c`, `model_create.c`, `model_free.c`, `memory.c`,
`effect_texture.c` and item-image recovery provide the shared types and helper
behavior. All retail resource branches and helper relationships are checked
against T2 instructions and independent C execution.

Five new units match: LoadStoryTextureArchive `800d5840/52`, LoadStorySprite
`800d6178/560`, LoadStoryClothing `800d63a8/60`, SetStoryClothingTexture
`800d63e4/396` and LoadStoryPortrait `800d6570/332`. Three complete drafts remain
outside matching coverage: UploadStoryTextureArchive `800d5874/608` differs in
four instructions selecting the global-base register; LoadStoryObject
`800d5e80/760` differs in seven model/asset register instructions; the
940-byte LoadStoryCharacter at `800d5ad4` compiles to 928 bytes with remaining
rectangle-pointer allocation and scheduling differences. The image retains
its established `-G0` profile without per-function exceptions.

The outer texture archive consists of a signed group count and per-group remap
flags followed by a count/offset table. Those outer offsets are relative to the
table itself, while inner bundles use the existing base-plus-four relocation.
The outer table pointer is cached; group and inner counts remain live. Remapped
groups consume slots from five downward, including empty groups. The remap flag
is read after image preparation for the pixel/palette pair and again after the
group for slot consumption. Both pixel and palette uploads execute even when
TIM parsing retains an earlier palette descriptor. GPU synchronization follows
every image pair; only the outer wrapper frees the archive.

Character loading interprets mode as signed 16-bit. Negative modes acquire
character-directory `.arc` data: -1 uploads original coordinates and leaves the
texture slot alone; lower values become mode four and remap both origins. Every
mode then acquires `.mdl`, creates and immediately frees a temporary model
instance, and returns the retained model asset. Nonzero modes read the freed
instance to patch faces. Faces are cached before GetTPage, while the header's
signed face count and character slot stay live. The slot decrements even for
nonpositive face counts. Object loading uses a full-word mode and the event
directory; nonzero modes upload `.arc` data through sprite origins, while zero
preincrements the sprite slot. It also reads its freed temporary instance,
patches palette/UV fields without changing texture pages, and decrements the slot.

Palette rebasing retains signed-short coordinate intermediates and an arithmetic
shift of the signed palette word. Character/clothing page updates preserve all
old page bits except the low five; odd character/clothing slots shift V by 128.
Object slot bits two/one shift V/U respectively, with byte wrap. Clothing scans
six signed model identities backward, keeps slot zero on failure and uses slot
six for identities at most ten. Slot six aliases the first two sprite-origin
pairs. Its GetTPage X comes from the chosen slot but Y comes from the current
character slot; no slot is consumed.

Named sprites use `.spr`, shift the shared TIM descriptor, upload both rectangles,
free the file, synchronize, initialize the live sprite slot and assign both signed
scales. An absent name copies the fifth flame sprite, retaining all template bytes
before scale assignment. The slot then decrements. Portraits use `.tim`; they
add slot times 32 to pixel Y and slot to palette Y, upload both rectangles,
initialize the current portrait sprite, synchronize, free the file and increment
the live portrait slot. Their return is zero. Clothing acquisition is the plain
character-directory `.mdl` file wrapper.

`tools/check_story_resources.py` reuses StoryMotionMachine and the existing
returning-ABI, owned-buffer, bundle/model, TIM and sprite expectations. The real
formatter, pointer relocation, TIM SDK parser, palette preparation, model
creation/free, heap allocator, sprite setup and GetTPage execute. File acquisition
and GPU upload/sync are supplied leaves that clobber caller-saved registers.
Retail, rebuilt and independently linked C pass 220 archive, 288 character/object,
73 sprite/portrait/clothing-file, 108 clothing texture and 30 boundary cases,
plus a twelve-call carried resource sequence. Whole heap and module buffers,
guards, helper order, upload rectangles/data and returns are compared.

Cases include negative/empty/live counts, nested relative and already relocated
bundles, remap flags changed during upload, all three TIM pixel modes, signed
coordinate/scale/palette edges, duplicate/default/missing clothing identities,
zero/negative face counts, live slot/descriptor changes, cached face pointers
with changed model headers, reads after temporary-instance release, template
padding, repeated model relocation and heap coalescing. These are bounded CPU
resource checks. No captured game data is committed, and no full disc transport,
GPU rendering, complete scene integration or ordinary-play validation is claimed.

### Exact mission actor resource loading follow-up

`src/game.exe/actor_resources.c` now replaces the former nonmatching source for
JP `8001bed4..8001c4c8`. The established retail instructions, definitions and
caller evidence above remain authoritative. The same read-only PC revision
`c3bbf1f12635002f6675aaee298b5d48813cbf2e` includes the analysis lead at
`private/tenchu2-campaign-20261108/jp-controllers/c/8001bed4.c`; T1's differing
`src/main.exe/HUMAN.C` model lifecycle at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` remains comparison context only.
No sibling code or game assets are newly imported.

Ordinary indexed face and definition traversal removes the extra induction
pointers. Reusing one phase selector for the character kind, face index and
texture index reproduces the register lifetimes visible in the retail body.
This yields the exact 168-byte frame and every instruction under the unchanged
main-image compiler profile. No unused locals, padding, register bindings,
volatile accesses, instruction patches or per-function flags are added.

The existing `check_actor_resources.py` now compiles the exact source at its
independent address. All 120 owned cases still agree with retail and the exact
rebuild, including whole heap state, alias caches, slot consumption, model face
bytes, GPU upload data/order, retained CLUT descriptors and empty-cast pack
lifetime. Its existing supplied file/GPU boundaries and ordinary-play limitation
are unchanged. The complete function contributes 1,524 text bytes and one function
to matching coverage; the five event drafts and all other unresolved boundaries
remain separately tracked.


### Game data module entry points and periodic mission arrows

Authoritative instructions and static references come from the user's hash-verified
JP `game/datamng.bin` (`e4c5075b7757c1649077c159bcae06f8c22935a23720c967a273511a021e281b`).
The already recovered main mission loop loads it at `800d0610` and calls
`800d0c60`, `800d0c90` and `800d1fa8` with main GP retained. The contiguous
`800d0c60..800d2f68` text contains no GP-based accesses; `-G0` is an image-wide
profile derived from those instructions. Prefix and trailing data are preserved
separately and do not count toward recovered C coverage.

Read-only PC checkout `c3bbf1f12635002f6675aaee298b5d48813cbf2e` supplies analysis
leads in `private/tenchu2-campaign-20261108/jp-game-module/functions.tsv` and
`c/{800d0c60,800d0c90,800d1b24,800d1f20,800d1fa8,800d202c,800d2d34}.c` within
that directory. Retail instructions and caller review correct its spurious
prefix-data entries and internal selector split at `800d12cc`. The separate
inventory currently has seven provisional entries and four reviewed exact bodies.
No generated decompiler output or game data is committed.

InitMissionEquipment `800d0c60/48` publishes the attack-table file result.
DrawEquipmentDescription `800d1f20/136` updates the retained POLY_FT4 coordinates
when either horizontal UV is nonzero, preserving all other primitive bytes and
submitting to the live ordering table. UpdateMissionScenario `800d1fa8/132`
dispatches map zero to training and maps 6, 21 and 23 to periodic arrows; its
previous equipment-update name was corrected in the main caller and bindings.
SpawnMissionArrow `800d2d34/564` preserves the signed flag and tick gates,
difficulty division trap, ordered RNG calls, wrapped position/direction math,
state-five height behavior, live player rereads and vector padding. All four
bodies match exactly under the unchanged default C flags plus the image's `-G0`.
Names are descriptive recovered identities, not recovered T2 debug symbols.

T1 at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` provides the GsSortPoly SDK
identity at `800641f4/452` through `config/functions.main.exe.tsv` and
`config/symbols.main.exe.txt`. Its original/rebuilt main images agree. Comparing
the corresponding T2 `80071bc0/452` body finds only eleven global-address
HI16/LO16 pairs and one JAL relocation changed: the other instruction words and
all branches agree. Work-buffer and screen-offset globals change to `800ceff0`,
`800cee5c` and `800cee5e`; the helper target changes from `80064154` to `80071d90`.
This corroborates the SDK binding and primitive ABI; no T1 gameplay implementation
is imported for these four data-module functions.

`tools/check_mission_scenario.py` reuses ThinkingMachine, the existing returning
ABI check, guarded owned state and independent RNG expectation. Retail, rebuilt
and independently linked C pass four file cases, 78 dispatch cases, 168 whole
primitive cases, 1,260 arrow gating/arithmetic cases, three divide-by-zero traps,
eight callback mutations and a 2,403-tick carried RNG sequence with five arrow
submissions. Cases cover signed/truncated arguments, integer edges, invalid
negative difficulty values, invisible/negative-width UVs, caller-clobbered
registers and cached versus live position/global reads. Actual RNG and SDK
trigonometry execute. File acquisition, training, arrow construction and polygon
submission are explicit supplied leaves; fonts, GPU pixels, complete training,
full equipment flow and ordinary play remain unverified here.


### Equipment description texture preparation

`src/game/datamng.bin/equipment_description_prepare.c` recovers the entire
JP `800d1b24..800d1f20` body. The verified JP module supplies instructions, caller
arguments, the description primitive and upload layout. The same read-only PC
revision `c3bbf1f12635002f6675aaee298b5d48813cbf2e` supplies the analysis lead in
`private/tenchu2-campaign-20261108/jp-game-module/c/800d1b24.c`.

Algorithm/source provenance is T1 revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, specifically
`src/main.exe/SetupTelop.c`, `src/main.exe/font.h` and
`src/trial.exe/TELOP.C` (the ordinary SetupTelop body). T1 main has the same
high-bit gate and an extra custom-star branch; the trial body lacks both that
branch and the initial high-bit gate. T2 keeps the gate but uses Krom2RawAdd for
all accepted character codes, including 0x8199. The sixteen-by-sixteen local
tile, fifteen populated rows, signed-short counters, byte-swapped glyph rows,
corner shade 0x1ce7, sixteen-character limit and primitive setup are verified
against T2. T2's VRAM origin is (0,480) rather than T1's (768,496), and its texture
V origin is 224 rather than 240. There is no custom font import.

T1 `include/psxsdk/libapi.h` corroborates Krom2RawAdd's unsigned-long argument;
it differs from Krom2RawAdd2's unsigned-short argument. The T2 BIOS trampoline
at `80066420` and existing JP main-function analysis corroborate that binding.
Using the correct declaration reproduces the code-point OR operand order. The
complete 1,020-byte body, including its 560-byte frame, matches without extra
flags, register bindings, padding or instruction edits.

`tools/check_equipment_description.py` reuses the data-module CPU machine,
returning-ABI check and guarded owned state. Its independent bitmap expectation
expands big-endian font rows and applies a vertical/horizontal white-neighbor
corner test to the unshaded pixels. All 480 uploaded bytes, clear/upload
rectangles, call order, full input/font/quad buffers and guards are compared.
Actual memset and GetTPage execute; font lookup, GPU clear/upload/sync and
polygon submission are supplied leaves that clobber caller-saved registers.

Retail, rebuilt and independently linked C pass 360 input/glyph/line cases,
27 missing/alternate-font cases, eight live callback mutations, two input aliases
and six carried prepare/draw cycles with four submissions. Coverage includes
invalid first/third-byte gates, one-glyph rejection, sixteen-glyph truncation,
missing-font width underflow, white/blank/asymmetric/checker/random synthetic
bitmaps, line truncation and signed overflow, live font/text changes, fill-before-
primitive setup, texture-page callbacks and retained primitive fields. No font
ROM data, captured game state or generated output is committed. These checks
do not establish GPU output, the complete equipment selector or ordinary play.


### Complete mission equipment selector

`nonmatching/game/datamng.bin/equipment_select.c` recovers the complete
`800d0c90..800d1b24` body from the verified JP module. The same read-only PC
revision `c3bbf1f12635002f6675aaee298b5d48813cbf2e` supplies analysis in
`private/tenchu2-campaign-20261108/jp-game-module/c/800d0c90.c` and the scalar
behavior reference in `crates/tenchu-core/src/tenchu2/equipment.rs`.
`crates/tenchu-assets/src/tenchu2/equipment.rs` corroborates the 16-byte grid
cells, description pointers and image archive entries. The old `800d12cc.c`
export is an internal continuation, not another function.

T1 revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
`src/main.exe/BriefingAndInventorySelectionScreen.c`, was inspected for comparison.
Its inventory, capacity, backup and command policies differ; no selector code
was imported. T2 retains unsigned-map defaults, six slots, initial unpaid grapple,
live stock reads, per-item caps, retained error descriptions, cancel refunds,
alternate-equipment flags and the final 30-byte inventory clear. The initially
uninitialized button register and history are deliberate retail behavior.

The 3,732-byte body, 256-byte frame and 52-byte switch table have the original
layout. One instruction differs: the selected-icon brightness load at `800d17c4`
uses 240 instead of -16. Both values store the same byte before its unsigned
reload, but the entire body and table remain outside registered exact C coverage.
No padding, register pins, extra compiler flags or instruction patches are used.

`tools/check_equipment_selection.py` reuses the existing returning-ABI CPU fixture
and `private/tenchu2-campaign-20261108/jp-equipment-oracle.jsonl`, produced by the
existing `equipment-oracle.py` workflow. Retail, rebuilt and independently linked
C pass all 88 traces / 26,100 updates. Frames compare stock, selection, capacity,
slots, descriptions, fades and sounds; cleanup compares carried inventory,
alternate equipment and cancellation. Every supplied drawing packet, helper
sequence and complete guarded owned buffer also agrees between implementations.

Additional checks pass 24 character/map/confirm/cancel cases, eight inherited
button/history cases, sixteen sprite-dimension/flag/rotation cases and five live
helper mutations. Actual pointer-bundle relocation/free dispatch and memset run.
File/image acquisition, sprite/background construction and drawing, description
helpers, controller input, audio, heap release, GPU calls and frame presentation
are explicit supplied boundaries. These are saved CPU records and bounded owned
fixtures, not rendered-pixel or ordinary-play validation.


### Complete mission training controller

`src/game/datamng.bin/training.c` recovers JP `800d202c..800d2d34` and its
forty-byte table at `800d0c38`. The verified module supplies every instruction,
the 64-byte frame, the 27 sixteen-byte lesson rows, four course bounds/start
indices, retained state and resource paths. The complete body and table match
under the existing module `-G0` profile without extra flags, padding, register
bindings or instruction edits.

Read-only PC revision `c3bbf1f12635002f6675aaee298b5d48813cbf2e` supplies the
analysis lead `private/tenchu2-campaign-20261108/jp-game-module/c/800d202c.c`,
lesson/data interpretation in `crates/tenchu-assets/src/tenchu2/tutorial.rs` and
the scalar behavior reference in `crates/tenchu-core/src/tenchu2/tutorial.rs`.
The source is reconstructed against retail rather than importing the port's
state ownership or presentation architecture. T1 revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` has no corresponding training
controller identified by the inspected main sources. Its
`src/main.exe/game_types.h` MODEL_POSITION/COORDINATE_POSITION definitions
corroborate the existing engine convention of viewing matrix translation as a
VECTOR, also used by already recovered T2 item code. No T1 training code is copied.

`include/mission_training.h` records reviewed layouts and descriptive names,
not original T2 symbols. Caption rows use unsigned image/line/voice/repetition
bytes; commands and action IDs are shorts. The guard-defeat test reads the adjacent
kind/state bytes as one halfword. Initial marker flags and per-vertex pulsing use
the previously reviewed model ABI; the draw mode remains six after submission.
The shared narration table is the existing IntroductionTracks binding.

`tools/check_mission_training.py` reuses ThinkingMachine, its callee-saved/GP/SP
check and the existing guarded owned-state helpers. It compares retail, rebuilt
and independently linked C across 886 cases: initialization and character images,
signed face counts and sprite dimensions, actual course entry and shuriken drops,
practice-guard resets, inclusive bounds, strict target radii, signed action timing,
short repetition overflow, all camera transitions, selection and narration gates,
caption cropping/wrap, target pulsing and eight live callback mutations. Independent
expectations cover state transitions, seed evolution, caption bytes, reminder
calls and marker translation; complete packets, helper order and owned buffers
also agree. Actual RNG and sine execute, while resource, actor/item, audio and
presentation calls are explicit supplied leaves. No new ordinary-play capture
framework or synthetic window input is used; rendered pixels and ordinary play
remain outside this bounded evidence.


### Retained main-image helpers

The verified JP instructions establish four previously source-less entries:
`80034838/8` returns zero; `80053534/8` and `800583ec/8` return without changing
the return register; `8005a208/20` copies the actor halfword at +10 to +8 and
returns zero. The last uses the existing reviewed Actor max_health/health ABI
and is descriptively named SetActorHealthToMaximum. It does not check whether
health increases, clamp negative values or perform healing effects.

The word at `80083f6c` is ItemHandlers[28] and points to `80053534`, corroborated
by the matching UpdateItems dispatcher in `src/game.exe/item_update.c`.
ControlNoopItem therefore has the existing ItemSlot callback signature. The PC
analysis at revision `c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
`private/tenchu2-campaign-20261108/jp-items/80053534.c`, also records its empty
body. No semantic name or original argument types are established for the other
return-only entries, so their address names are retained instead of transferring
ambiguous T1 stub names.

Aligned whole-image scans of verified GAME.EXE and all three game overlays find
no direct JAL or full-address references to the other three helpers, and only
the handler-table pointer to ControlNoopItem. This does not prove they are
unreachable by constructed pointers. All four standalone C bodies match every
instruction under the unchanged main-image profile, and the full rebuilt images
retain the same bytes. No code is imported from a sibling repository.


### Complete game movie streaming engine

`src/game/movie.bin/{movie_open,movie_callback,movie_frames}.c` recovers all
eleven game-specific bodies in `800d0668..800d0dbc`: 1,876 exact text bytes and
the eight-byte clear rectangle at `800d0610`. The verified JP module SHA-256 is
`cbb929ecfa8b1b3b162f05548eacade56ed6d0b2e0cad2de2f2f1c9f235dcd19`.
Main-image `RunMovieSequence` loads this module at `800d0610` and calls its
open/decode/close/volume entries. The complete contiguous instruction review
establishes the seven internal bodies and their callback/call relationships.
The module has inherited main GP `8008e464`, but its 4,776-byte text region has
no GP-relative accesses. Its `-G0` setting is shared by matching, build and
independent fixtures. No compiler options or source padding were added to
individual functions.

Read-only T1 revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
`src/menu.exe/OPMOVIE.C`, supplies the established movie algorithm and naming
leads, checked against every T2 instruction. The macroblock expression's original
parenthesization also reproduces T2's multiplication order and stack allocation.
The T2 callback updates its stored image index with XOR independently of the
saved index used for upload; this ordinary field expression matches its extra
move and schedule. The source does not use register bindings or artificial
locals to recover the match.

T2 uses a 48-byte decoder without T1's absolute-rectangle field, 0xf000-byte VLC
and 0x3000-byte image buffers, 4500-iteration polling, bitwise index toggles and
unconditional CD speed setup. It has no T1 first-slice remainder handling,
resolution-change clear, filename-version append, timeout printing or close-time
pad reset. T2 adds restart on next-VLC failure, back-location fallback, draw-upload
suppression and a separate signed-short volume entry. Initialization stores the
complete RGB mode while graphics setup receives its low halfword. Search/retry,
retained fields, pointer reloads, signed slice overflow and helper order follow
T2 instructions. These names are descriptive, not recovered T2 debug symbols.

T1 `include/psxsdk/{libpress,libcd,libgpu}.h` corroborates the SDK prototypes,
32-byte StHEADER, 64-byte DR_ENV, 92-byte DRAWENV and 34816-halfword VLC table.
T2 GetDrawEnv `8006cdb8` independently copies 92 bytes; the streaming instructions
confirm header/frame/dimension offsets and all decoder members. The existing main
BackgroundRed/Green/Blue bindings are adjacent; BackgroundColor is an alias for
those same three bytes. Read-only PC revision
`c3bbf1f12635002f6675aaee298b5d48813cbf2e` supplies SDK address leads through
`private/tenchu2-campaign-20261108/jp-current-functions.tsv`, corroborated by
T2 callees. In particular, StGetBackloc's return and CdlLOC writes were reviewed
against `800671ec/72`. SDK implementations have not been imported from T1;
T2 streaming-library sizes and instructions differ.

`reference/game-movie-functions.tsv` records all eleven reviewed game boundaries.
The inventory has eleven provisional/reviewed game entries, 24 provisional SDK
entries, no gaps or extent conflicts, 24 external call targets without entries
and no unresolved data-pointer targets. MDEC/VLC interior labels still require
classification; SDK entries are not a completed function census. The remaining
2,900 SDK text bytes and module state/table data remain disc-owned.

`tools/check_movie_stream.py` reuses ThinkingMachine and the existing guarded
state, whole-buffer comparison and saved-register/SP/GP checks. All 536 cases
pass retail, rebuilt and independently linked C: 51 setup/volume/open/close,
93 CD retry/header/VLC/timeout, 240 decode arithmetic/restart and 152 slice
callback/buffer/live-mutation cases. These include the last successful and first
failed 4500-attempt acquisition, unsigned header dimensions and frame bits,
signed-short dimension/coordinate overflow, negative back-location results,
ignored VLC status, full RGB mode, saved-volume fallback and live pointer/mode
mutations. Carried open/four-frame/close flows execute the actual acquisition,
VLC and synchronization helpers;
separate twenty-slice chains verify alternating image buffers and exact completion.
All helper sequences, arguments, output rectangles, owned buffers and guards agree.

CD transport, MDEC/VLC decoding, allocation, audio and GPU operations are supplied
leaves that clobber caller-saved registers. Frame lifecycle fixtures supply MDEC
completion at the output boundary; callback fixtures execute the actual callback
separately. Worst-case nested frame/VLC polling is split into its two actual
4500-attempt loops, avoiding 20.25 million supplied CD calls without claiming
real-time behavior. No video pixels, audio stream, interrupt timing, device
integration or ordinary play is established by this bounded fixture. The existing
main-image movie sequence checker remains a separate dispatch/restoration check.


### Main-game dispatch and terrain/AI data ownership

Three C data sources now replace 564 bytes of raw main-image data. The input is
hash-verified JP GAME.EXE (`3bbc636c1d18dba2827b61dab84ae247218d7073eab7482ce382d15402dd829b`),
with the existing typed callers and linker bindings establishing every table's
layout and use. This is source reconstruction of program dispatch/parameters,
not an import of game assets. T1 data is not substituted.

- `actor_dispatch_data.c`, `80083500..800835fc` (252 bytes): the twelve actor-state
  handlers; the sixteen material-pair ledge rules; seven attacker/victim stealth
  action pairs; independent swimming, corpse and general terrain corner arrays;
  sixteen wall angles, sixteen escape-direction pairs and sixteen blocked-
  transition rules. The next table begins exactly at `800835fc`. The zero bytes
  after the twelve handlers belong to TerrainLedgeTransitions, not a handler
  sentinel. Repeated corner/policy arrays retain their separate storage.
- `actor_thinking_data.c`, `800835fc..800836c0` (196 bytes): seventeen eight-byte
  thinking registrations, six weapon-category combat handlers, four difficulty
  probabilities and two five-entry combat-range rows. The registrations retain
  their signed-short codes and compiler-generated zero alignment bytes. There is
  no inserted terminator or missing-code fallback. Heavy/blade callback aliases
  remain explicit and the zero range entries are unchanged.
- `item_dispatch_data.c`, `80083efc..80083f70` (116 bytes): all twenty-nine item
  callbacks in original handler-index order. The final entry is the verified
  ControlNoopItem; the following bytes are MissionItemPlacements. Named bindings
  for the two blade drafts and caltrop, grenade and smoke controllers now allow
  their references to resolve in standalone data fixtures as well as full builds.

The existing T2 sources `actor_dispatch.c`, `actor_thinking_setup.c`,
`actor_bait_setup.c`, `actor_combat.c`, `actor_approach.c`, `actor_blade.c`,
`actor_heavy.c`, `actor_unarmed.c`, `actor_ranged.c`, `actor_flank.c`,
`actor_guard_home.c`, `actor_swimming.c`, `actor_death.c`, `actor_transitions.c`,
`actor_wall.c`, `actor_wall_enter.c`, `actor_jump.c`, `terrain_probe.c` and
`item_update.c`, plus the existing attack-start/ledge-entry drafts, supply typed
consumers. The full image comparison and linker map verify all fourteen table
addresses and every named function-pointer relocation. Prior PC function leads
remain at `c3bbf1f12635002f6675aaee298b5d48813cbf2e`; no sibling files are modified.

The build, matching command and independent fixture linker now support explicit
initialized-data ownership. Source-only data units have an empty function list
and no text extent; their byte/unit accounting is separate from recovered code.
All ownership checks still reject overlaps, partial/empty text declarations,
misalignment, out-of-payload spans and unowned output. MIPS BFD requests an empty
synthetic `.rel.dyn` output when linking address-word initializers. That section
is explicitly placed and asserted empty, rather than discarding possible runtime
relocations or relaxing orphan-section checks. Inspected output has no remaining
relocations.

All three standalone data matches and independently relocated data fixtures agree
with every original byte. The full thirteen-image build remains exact. The
existing AI setup/input checker passes 1,914 cases; actor dispatch/environment
checks pass 3,134; item update and held-item checks pass 560, for 5,608 total.
The 29 build/tool tests include data-versus-text coverage, data/code overlaps,
missing ownership, alignment and bounds. Python lint/format passes all 195 files.
These are byte/owned-state checks, not new ordinary-play evidence. Exact function
and text totals are unchanged.


### Verified shared engine in TRIAL.EXE

Source input is the hash-verified JP TRIAL.EXE
(`68f4ae7fcda79557719e4067f51918a2759e4976039bec6e5012d346ab957a7e`).
The 22 C sources are reused directly from this repository's main-image recovery
at `9b41695`; their original T1/PC provenance above remains applicable. No code or
assets were imported from a new repository. The read-only reference revisions
remain T1 `78c1d9725eb5bd7da87b974ab87a3395f36619d8` and PC
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`.

The candidate search uses this repository's `tools/t1_candidates.py` fixed-bit
matcher and the reference decomp's `tools/shared_symbols.py` /
`tools/reloc_c_literals.py` ELF relocation reader. Only operands covered by actual
C-object J26, HI16/LO16 or GP-relative relocations may differ. Registers, branches,
constants, structure offsets and instruction ordering remain fixed. The inferred
symbols must agree across all references; fresh compilation/linking and complete
image equality then verify each adopted candidate. Generated search/disassembly
artifacts remain ignored. The larger search result is not counted as recovered C.

Reviewed startup instructions at 80059664/80059668 construct GP 80083a44;
800595f8..80059618 clear BSS from 800841a0 through 800cc2c8 (exclusive).
`config/trial.exe.symbols.ld` records this engine batch's relocated calls/state;
`reference/trial-functions.tsv` records its 28 individual boundaries. The manifest
compiles the original sources at the trial addresses without compiler-profile,
field-layout or algorithm changes. This is 10,644 exact text bytes in 22 units,
including 24 reviewed scratchpad-stack instruction bytes in ProbeTerrain.
The same recovered function in two executables counts as two image-local bodies,
not two independently discovered algorithms.

The six motion functions start at 8001b37c. Terrain/collision sources start at
8002c8d0, model/geometry helpers at 8002e680, and vector rotation/length/cosine at
80040c24; RotateVectorS is at 80042078. GetVectorLength has two relocation-only
candidates. VectorCosineS actually calls 80040cd0, resolving that binding without
arbitrarily selecting the first match. The body at 80051b20 remains disc-owned.
The spline basis (264 bytes at 80077a80), projection origin (eight bytes at
80083ac4), terrain corners/blocked rules (32 bytes at 80079308), terrain file
formats/directory and collision-overflow message all match the corresponding
main-image data. Trial program-data ownership is not claimed by this code batch.

`tools/check_trial_engine.py` uses the existing geometry Machine and motion fixture
with explicit target addresses. All 22 sources are also independently linked into
a bounded high-RAM reservation; reviewed entries redirect there while their calls
and data references use the actual trial bindings. The 1,905 owned cases compare
retail, rebuilt and independent C: 110 tangent/seek, 176 pose/playback, 681 movement/
direction, 358 terrain, 53 collision, 84 model-dimension and 443 vector cases.
The test reuses the existing spline, pose, movement and dimension expectations.
It verifies signed arithmetic, interval narrowing, masks, root motion, held/skip
states, cached terrain queries, scratchpad probes, positive-count rays, collision
reset/registration/deferred removal and direct-query mask/count bypass. Vector
checks include large magnitudes and aliased direction outputs. SDK sine/cosine,
atan, square root and memset execute actual trial instructions; the existing GTE
leading-zero and spline-operation models and coordinate-publication leaf remain
bounded hooks. All returning saved registers, SP/GP and owned buffers/guards agree.

The terrain initializer runs its negative-map reset path in this fixture; file
loading/path selection is not newly tested for trial. Positive-count ray cases do
not cover normalization. Collision generation, nearby lookup, model projection,
vector rotation and full rendering are byte-matched but not newly exercised by
this fixture. Main geometry/motion regression checks still pass after the target
parameters were added. These results do not establish editor gameplay, device
integration, a complete function inventory or ordinary play. The remaining trial
boundaries, unique editor logic, its three modules, SDK and data remain open.


### Shared trial actor controllers and their switch tables

This batch reuses 23 unchanged `src/game.exe/actor_*.c` sources from the main
recovery at `ea8290a`, retaining their T1 and PC provenance above. The original
JP TRIAL.EXE hash remains
`68f4ae7fcda79557719e4067f51918a2759e4976039bec6e5012d346ab957a7e`.
The same relocation-only comparison and read-only reference tools described above
establish 32 further image-local bodies. Named calls, actor/global accesses and
field offsets agree across the batch and with the previously adopted core.
Fresh compilation and full-image equality verify 16,760 text bytes, including
24 reviewed scratchpad-stack bytes in actor frame traversal.

The main-image C object relocation records also identify anonymous `.rodata`
references. HI16/LO16 instruction pairs yield trial section bases, and every
address-word entry is compared with the corresponding relocated instruction
before adopting the spans. Wall control owns 184 bytes at 800123e8 (46 targets),
ledge control owns 68 at 800124a0 (17 targets), and splash dispatch owns 24 at
80012788 (six targets). Burn construction owns fourteen initializer bytes at
8001282c. No following alignment bytes are counted as source data. The compiler
then reproduces all 290 bytes exactly. Independently relocated fixture copies
also regenerate their switch targets rather than copying retail address words.

External data review confirms the 240-byte ActorCommandTables at 8007913c and
32-byte TerrainWallAngles at 800792a8 match their main counterparts. The twelve
actor-state pointers at 8007922c keep trial targets; the shared wall, ledge and
jump entries agree with the separately compiled function starts. The other state
handlers remain disc-owned. CurrentActor and the related position/motion/rotation/
velocity/input/action globals relocate consistently to 80084220..8008424e.
ActorCount, Actors, PlayerActor, collision state, camera state and MissionStats
likewise agree across their consumers. AttackDefinitions refers to 800d8a2c;
its storage is not claimed as part of the startup-cleared trial BSS.

`tools/check_trial_actors.py` reuses the existing bounded machine, motion helper,
guarded reads/writes, independent source linker and the established actor record
layouts from the action/recovery/jump/wall/equipment fixtures. Its 892 cases
comprise 126 action/overlay, 96 recovery, 252 jump, 378 wall/ledge and forty body-
collision checks. Retail, rebuilt and independently relocated C agree on full
owned records, helper calls, saved registers, SP/GP and guards. Tests retain the
selection failure/fallback asymmetry, player-only effort overflow, recovery root
commit gates, signed frame/loop transitions, wall item dispatch, signed-short body
dimensions and deferred collision removal. Actual contact reset, movement and
collision registration code runs; supplied leaves clobber caller-saved registers.

Motion selection, command replies, root world points and external action/audio/
ledge leaves are supplied. These tests do not establish the complete frame loop,
state dispatch, target selection, audio delivery, full equipment lifecycle, carry,
falling/environment integration, wall entry, jump startup, defeat accounting,
splash/burn/shadow output or ordinary play. The pre-existing main-image evidence
for those sources remains separate. The 1,905 trial core cases still pass with
the expanded source set. All thirteen images remain exact, with 29 tool tests and
197-file Python checks passing. The trial inventory remains a partial reviewed
set; unique code, SDK, other data and all three trial modules remain open.


### Trial actor-update variant and loadable input dependency

`src/trial.exe/actor_update.c` starts from the reviewed main-image actor update at
`e2d71f7` and is verified directly against JP TRIAL.EXE
(`68f4ae7fcda79557719e4067f51918a2759e4976039bec6e5012d346ab957a7e`).
Its 8001ceb8..8001d4dc span is 1,572 bytes. The caller UpdateAndDrawActors already
names this start; the returning epilogue and following physics entry establish
its end. The separate source exposes the two real behavior differences without
changing the main game: every map uses the eligible NPC water-avoidance policy,
and categories 00/10 receive a camera-distance gate after PlayMotion. The gate
compares GetHorizontalDistance with ModelDepthLimit*16, including for the player,
and retains prior travel/effort and pose updates. The argument actor's category
and the live CurrentActor's position remain distinct reads after the callback.
CameraReferenceView at 80089d80 is independently corroborated by the shared camera
initializer candidate; the distance routine reads its first three coordinates.

All remaining fields, arithmetic, state ordering, offscreen pose exceptions, foot
selection/water placement and target/head tracking are retained from the verified
main source. The complete trial C body matches without padding, compiler-only
locals, register pins or instruction transformations. Independently linked C
uses its own text location with the actual trial symbols and inherited GP.

The unchanged main `file_begin.c` unit adds three verified trial functions /
328 bytes at 80015850. Its actual instructions and the initialized word at
80012804 establish the default overlay slot 800cc2c8. The wrapper stores that
pointer into FileReadBuffer (80083a70), sets FixedFileReadBuffer (80083a74) to one,
and calls LoadFile at 80015528. The exact target compile verifies the named
references for the read/poll/allocation helpers as well.

LoadModule callers pass the full original path strings: mapmake at 80012b78 via
80045508/80045578 (S3's 8001 high half is set at 80045488); datamng at 80012bcc via
800499b0 (A0 high half at 80049948); menulay at 80012eb8 via 80052c0c (high half at
80052c08). The three headerless trial image specifications record load 800cc2c8
and GP 80083a44. The input call at 8001cf60 goes to 800cc76c, exactly offset 4a4
in the hash-verified trial data module
(`6dcf98420f36359d7c7c3c2e66971a609ae7542ae1269ad05e177d74b011b674`).
Those module instructions load CurrentActor and PlayerActor and begin the input/
AI dispatcher; they are not part of the executable's source coverage. Module
section bounds, compiler profile and bodies remain to be recovered. No module
assets or bytes are imported into source control.

`tools/check_trial_actor_update.py` reuses the main actor-tail case builder and
owned record layout, existing read/write helpers, bounded square-root machinery,
independent linker and saved-register/SP/GP checks. The 1,103 retail/rebuilt/
independent-C cases comprise 320 water/order/context, 728 distance/live-callback,
43 feet/travel and twelve module-handoff cases. The distance matrix checks player
and NPC paths, categories 00/10/20/70, visible and offscreen pose states, strict
threshold equality and original square-root quantization: X separations +/-17
return 16, while +/-18 return 18. Pose callbacks also change the original actor's
kind and current-actor pointer to verify the two later reads remain live.

The fixture's initial mathematical-distance expectation was corrected after
executing the original GetHorizontalDistance; recovered C was already byte-exact.
It also verifies player effort/travel before distance rejection, suspended context
retention, foot/water/height arguments, helper ordering, output records and guards.
The module wrapper retains the fixed destination and passes the file-helper reply
through, including null. Physics, overlay input, state dispatch, projection/pose,
coordinates, terrain and file acquisition are supplied leaves. Actual distance,
square-root and preserved arithmetic execute the trial instructions. These cases
do not establish full tracking coverage, file/device transport, running trial
modules, rendering or ordinary play; read setup beyond the loader handoff is
byte-matched but not newly runtime-checked here.

All thirteen image comparisons remain exact with the newly recorded module VMAs.
The existing 1,905 core and 892 actor cases also pass, for 3,900 bounded trial
cases total. The 29 tool tests and 198-file Python checks pass; all 64 reviewed
trial entries have their original linker addresses. The full recovery remains
incomplete, with main matching drafts and the trial module/input bodies still open.

## Trial data-overlay AI recovery

The initial trial module batch uses the already reviewed main sources at T2
revision `cd92df5`; their T1/PC provenance remains recorded above. The read-only
T1 tools `tools/reloc_c_literals.py` and `tools/shared_symbols.py` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` inspect object relocations and infer
candidate names. Only real relocation operands are masked. Registers, branches,
constants and actor/thinking field offsets must agree; inferred references are
reconciled with the previously verified trial executable symbols. Fresh target
compilation and the complete image comparison establish each adopted span.

The hash-verified trial data module
(`6dcf98420f36359d7c7c3c2e66971a609ae7542ae1269ad05e177d74b011b674`)
loads at 800cc2c8, as established by the prior loader/caller review. Its contiguous
code starts at 800cc50c after the attack-table path and a six-byte damage-alert
initializer. The final SampleActorSurroundings epilogue ends at 800d44d4, before
command/actor data. No instruction in this text region uses GP. The image now
explicitly uses G0, while inheriting executable GP 80083a44 for its callees.
Recompiling the existing main sources with that profile exposes 22 unique
whole-unit matches. All fixed operands agree, not merely instruction shapes.
The anonymous initializer relocation identifies 800cc504; its six constant bytes
agree and are owned separately from the following padding.

These 22 units, the stationary entry and the shared game-module attack-table
loader recover 26 functions without changing existing C. Three small trial source
units recover five additional bodies: SetupActorThinking at 800cc674 has the
same nibble/table assignment but no map/difficulty substitutions; ThinkActorSleep
at 800cfc74 and the approach/home/flank entries at 800d0cfc/800d0d04/800d0d0c
each return zero. The seventeen `(code, function)` records at 800d9980 establish
those identities and resolve the ambiguous stationary body at 800cfc6c. The
player-input unit separately identifies ignore and controller-one/two wrappers
at 800cf450/800cf458/800cf488. Empty routines are actual retained trial behavior,
not placeholders for missing algorithms. The table remains original data.

`reference/trial-datamng-functions.tsv` records the 31 reviewed entries and sizes.
The separate automatic inventory has fifty provisional functions, with no current
gaps, extent conflicts, internal call targets or data-pointer targets lacking an
entry. Its eighteen external call targets remain outside that module inventory;
automatic entries are not all reviewed. The input dispatcher and eighteen other
bodies remain unrecovered. `config/trial_datamng.bin.symbols.ld` includes verified
executable bindings and adds the new overlay/helper references. Shared source
recovery contributes 8,884 text bytes in 27 units plus six rodata bytes, counted
separately from preserved command/actor/AI tables and other module content.

`tools/check_trial_ai.py` reuses `check_actor_alert_programs.base`, the owned
layout/constants from the idle and alert fixtures, and
`check_actor_combat.ranged_dog_cases`. It loads the trial executable and overlay
into the existing bounded trial machine. The independent-source helper now accepts
an image target and derives its base/profile from configuration; the existing
executable default is unchanged. All 27 overlay units compile independently in
high RAM, with the six-byte initializer relocated alongside its function. Calls
to recovered overlay functions redirect into those fresh sources; actual trial
SDK RNG, direction/steering, item and combo code execute. The SDK rand at 80071d80
uses LUI 800d plus signed offset be38, hence seed 800cbe38. The first fixture
mistakenly used 800dbe38; fixing that fixture address restores the original LCG
sequence. No recovered C change was needed.

The 1,994 passing cases comprise 456 ranged, 87 dog, 360 idle/alert programs,
624 assignment/stub checks, 36 alert/radar edges, 420 carried sentry ticks and
eleven controller/file handoffs. They verify strict ranged thresholds, counter/
angle wrap, item and combo selection, retained dog behavior, unchanged slots for
controller assignment, absence of main-map AI overrides, signed alert duration,
radar sentinels, original RNG order and carried timer/input state. Full owned
records, helper order, guards and returning saved registers/SP/GP agree. Action
and voice requests, controller acquisition and file transport are supplied leaves,
with caller-saved registers clobbered. Combat dispatch, pursuit and terrain
sampling are byte-matched but not newly covered in full by this runtime fixture;
hardware, complete trial play and rendering are not claimed.

All thirteen full-image comparisons, 29 tool tests and 199-file Python checks
pass. The existing 1,905 trial engine cases also pass with the target-aware
independent linker. Totals are 623 exact C image-local bodies / 335,320 text bytes /
472 units, plus the unchanged three main data units / 564 initialized bytes.
All source and metadata are original reconstruction; no module bytes, assets,
generated instructions or RAM captures enter Git. The complete goal remains open.

## Trial input dispatcher and escort patrol

This increment starts from local commit
`57195309c942e5600a61221b6463271126d683a1`. The main
`src/game.exe/actor_input.c` and `src/game.exe/actor_patrol.c`, existing actor/AI
layouts and owned input/alert fixtures provide the starting source and checks.
`../tenchu-decomp/src/trial.exe/THINK.C` at unchanged read-only revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` is a behavior reference for secondary
player perception and escort following. T2's copied-actor transaction, fields,
thresholds and state control differ; T1 constants and layouts are not imported.
All adopted behavior is checked against the hash-verified T2 trial executable
and data module identified above.

The trial caller at 8001cf60 enters UpdateCurrentActorInput at 800cc76c.
The body ends at 800ce000 (6,292 bytes). Its complete C draft preserves the
separate live-actor and copied-actor sight calls. The second call uses an entire
360-byte Actor with only target replaced by PlayerActor. A signed-halfword result
of one accepts the full copy through the then-current CurrentActor, publishes
that live actor as PlayerSpotter and increments SaveState's detection byte.
Rejection restores the saved facing cache; both paths use the copy's target
distance. The input body also confirms the local-alert category mask, injured-kind
exceptions, earlier player forced-input expiry and absence of main tutorial and
e0/f0 detection exemptions. The new symbol bindings come from these actual
caller operands, including pad history at 80016994, sight at 800ce1d0 and the
overlay radar/perception globals at 800d9950..800d9a80.

The draft compiles to 6,276 bytes with the verified G0 image profile. The original
radar branch at 800cd644..800cd658 contains an unused load on its category-10
path. The readable wrapped conditional omits that load and associated jump.
Every instruction outside that branch agrees after correcting internal targets
for the sixteen-byte displacement. The draft is deliberately unregistered in
`config/units.json`: it contributes no exact-C bytes. The complete function extent
is recorded as a reviewed draft in `reference/trial-datamng-functions.tsv`.
The main victory, sight and chase drafts were also compared against their trial
counterparts: text extents agree, but existing stack-frame/save-offset gaps remain
(352, 1,840 and 432 bytes respectively). They are not adopted trial C coverage.

The separate trial ThinkActorPatrol at 800d010c..800d0490 matches all 900 bytes.
Its identity is fixed by behavior registration code eight at 800d9980 and the
mission callback assignment at executable 8004ac64/8004ac6c. The shared main
source only retains unconditional distance computation and ordinary patrol;
trial additionally handles kinds 10/11, mission mode four, alert turns and escort
following. Direct original reads identify the unsigned mission flags halfword
at 800bad1e and signed state at 80083e68. Executable 80051fa8 selects a seven-way
mission-mode table from the flags' low nibble. The state is initialized at
8004999c, becomes one at 8004ab64, two at 8004ac48 and three at 8004acd0. State
two installs the patrol callback until the embedded target angle is within 300
and the tick gate passes. TrialMissionFlags and TrialEscortState are descriptive
reconstructed names; full mission/editor structure recovery remains open.

The patrol source preserves a 40-byte frame, exact call order and separate
embedded/global thinking accesses without padding or compiler-only scaffolding.
Its unconditional SquareRoot0 precedes forced-input gating. Distant kind-11
calls use period 120, kind-10 alert turns use period 30, and following starts
above distance 750. Both axis distances use signed absolute arithmetic with an
8,000 limit. Following clears only forward input for a floor delta strictly
outside +/-5,000, retaining the missing-floor sentinel exception. The far kind-10
steering call rereads CurrentActorPosition rather than reusing the earlier
actor-position delta.

`tools/check_trial_ai.py` adds 412 owned patrol cases using the existing trial
machine and independent-source linker, bringing that checker to 2,406 cases.
The route-input callback is a supplied single-argument leaf; actual original
direction, steering, square-root table and RNG execute. Checks cover the turning
and range boundaries, separate/aliased thinking state, negative alerts and ticks,
random consumption, cached-position differences, wrapped squared distance,
action-before-route order and forward-only ledge suppression.
`tools/check_trial_input.py` reuses the same machine/layout and the main input
row builder. It independently links the complete draft at 80180000 and compares
retail, rebuilt and draft state across 930 cases: 178 shared, 632 trial-specific
and 120 carried player updates. Sight callbacks verify the entire temporary copy
and can switch CurrentActor before acceptance; visibility values include 0x10001
to test narrowing, and detections start at 255 to test wrap. Player forced-input
turn expiry advances the actual LCG and carries walking input, pad history and
alert countdown across calls. Supplied callbacks clobber caller-saved registers;
owned actor/brain records, guards, helper order and returning SP/GP/saved registers
agree. Sight/terrain sampling, behavior, action, voice and route-input boundaries
remain supplied; no new hardware, rendering or ordinary-play claim is made.

All thirteen image comparisons, 29 tool tests and 200-file Python checks pass.
The overlay inventory now has fifty provisional / 33 reviewed boundaries, no
gaps or conflicting extents, and eighteen external call targets outside that
inventory. Exact C coverage is 32 overlay bodies / 9,784 text bytes / 28 units
and 624 image-local bodies / 336,220 text bytes / 473 units overall. The input
draft and preserved data/SDK spans remain separate. No copyrighted binaries,
assets, generated disassembly or RAM captures are committed.

## Trial player setup, route input and lost-target waiting

Starting from local commit `439fe42`, the existing main
`src/game.exe/actor_patrol_input.c`, `src/game.exe/actor_wait.c` and
`nonmatching/game.exe/mission_actors.c` provide source candidates. Main owned
patrol/search/mission-loader checks supply edge-case patterns and arithmetic
expectations. The unchanged read-only T1 reference
`../tenchu-decomp/src/trial.exe/HUMAN.C` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was reviewed for ControlTraceLine;
its route format, waits and range/angle rules differ and are not imported into
T2. Trial code, fields and calls below are verified against the original JP
executable and module hashes already recorded.

GetActorPatrolInput at 800ced4c..800cf330 is 1,508 exact C bytes. The trial
waypoint remains twelve bytes but uses a signed direction halfword at +8 instead
of the main turn byte. The actor patrol field at +da is a signed traversal step,
not the main wait counter. Reaching the first point with a negative step restores
forward motion. A following waypoint with wait -1 either closes a route whose
current coordinates equal the first point or reverses its direction. Waits on
the departed point turn toward the four direction angles at 800d9a0c, narrow
turn/pause counts to bytes and wait for the current actor's animation loop count.
The table bytes decode to 2048, 3072, 0 and 1024; the table and following padding
remain disc-owned rather than claimed as recovered source data.

The body first rejects missing routes, the argument actor's forced input and
action 707. Its random idle action still consumes RNG before testing health.
Both original square-root calls remain: coordinates whose absolute X and Z are
below 32767 first take a discarded call, then every path takes the unconditional
call, including wrapped squared distances. Terrain avoidance checks the argument
actor's embedded floor/material data and turn speed, but publishes forced input
through CurrentActorThinking. Cached flags 48000, a forward floor delta outside
+/-5000 (except the missing sentinel), or qualifying forward water beyond 3000
select a clear left side before a clear right side. Existing input is retained.
Ordinary steering uses the argument actor's rotation/turn; waypoint turns and
animation waits use the live CurrentActor. These context distinctions and all
four divide-by-zero sites are retained. The signed-halfword angle subtraction
before its 4095 mask reproduces the original unsigned halfword loads.

ThinkActorWait at 800d3774..800d3c3c is 1,224 exact C bytes. Its alert branch
shares main waiting arithmetic but omits the main e0/f0 alert override. After
visibility -2/-1 clears search memory, mission modes three/four retarget
Actors[1] unless the current actor's category is 60. Visibility two clears the
same memory without that retargeting. The original reads 800bad1e after the
thinking stores. Executable 80049954 and 80049d74/80049d78 establish the mission
record base 800bab18 and flags offset 206; 80049a7c, 80049aa0 and 80051fb0 onward
also use the map selector at offset 204. `include/trial_ai.h` records only this
reviewed prefix, with preceding bytes explicitly unknown. Full editor-record
extent and field recovery remain open. The existing TrialMissionFlags linker
name remains an address alias for fixtures; C accesses the actual record field.
This representation prevents the standalone-global draft's premature flags
load and reproduces the original memory order. The prior 900-byte escort patrol
still matches with the shared header.

The caller at executable 80049ad8 identifies the trial LoadMissionActors at
800cc53c..800cc674. Here the function creates only the player at a zero VECTOR,
assigns controller-one input, clears its thinking ID, sets difficulty two and
resets the AI/radar globals. Sight limits use the post-callback ModelDepthLimit
times sixteen, followed by the original signed wrapping multiply/divide-by-ten
arithmetic for crouched ranges. The unused second caller argument is preserved
in the shared prototype. The complete draft compiles to the correct 312 bytes;
eleven instructions still differ only in stack-frame/vector/save offsets.
Original frame size is 232, while readable C needs 40. No unused arrays, register
bindings, padding or instruction patches were added; it remains outside exact C.

`tools/check_trial_routes.py` reuses the existing trial AI machine, record layout,
main patrol POINTS address, bounded SDK math and signed division helper. Per-machine
leaf sets let this checker execute the actual route helper while the existing
escort fixture retains its explicitly supplied route boundary. All thirty exact
module units compile independently; the initializer draft is linked separately
at 8018e000 with an overlap check. The 1,439 passing retail/rebuilt/independent-
source cases comprise 547 route cases, 716 waiting cases, 56 initialization cases
and 120 carried wrapper/route ticks. They include sentinel reversal/closure,
byte narrowing, animation waits, actor/global context separation, retained root
calls, left-side priority, original traps, target-category filtering, signed
alerts, RNG order, timer saturation and live actor/brain/player changes.

The independently linked waiting function compares its callback slot with its
own relocated address. The fixture supplies that corresponding address, verifies
the slot is unchanged and normalizes only that known pointer before comparing
records. Creation checks verify the zero origin and difficulty before supplying
an owned actor; actual SetupActorThinking executes. Callback changes to the depth
limit and PlayerActor test that later stores use the live values. Complete owned
records, guards, helper order and returning saved registers/SP/GP agree. Creation
and action bodies remain supplied boundaries. These fixtures do not prove actor
resource construction, hardware, rendering or ordinary play.

All thirteen image comparisons, 29 tool tests and 201-file Python checks pass;
the existing 2,406 trial AI and 930 input cases also pass. The overlay now has
34 exact C functions / 12,516 text bytes / 30 units, plus six read-only bytes.
Its fifty provisional boundaries include 36 reviewed entries (34 exact and two
drafts), fourteen unrecovered candidates, no gaps/conflicting extents and eighteen
external call targets outside the inventory. Global exact C totals are 626
image-local bodies / 338,952 text bytes / 475 units. Main coverage is unchanged;
original assets, binaries, generated analysis and captures remain outside Git.

## Shared trial melee controllers and empty item choice

Starting at local `7401e94`, the already recovered main
`src/game.exe/actor_blade.c`, `actor_unarmed.c` and `actor_heavy.c` provide the
trial source candidates. Their earlier T1/JP provenance remains as recorded
above. This increment imports no new sibling code or data. Identity is verified
against the JP trial overlay's combat table at 800d9a18, its direct calls and
the original image hashes, rather than inferred from unavailable debug symbols.
The six table entries select unarmed, blade, heavy, heavy, ranged and blade.

ThinkActorBlade at 800d0e60..800d1bf4, ThinkActorUnarmed at
800d1bf4..800d282c and ThinkActorHeavy at 800d282c..800d31b4 match all
3,476 / 3,128 / 2,440 bytes using the existing main sources and module G0
profile. The original close-facing attack-failure branch and the following
medium-facing defense branch each acquire the live actor before converging on
the target-state check. Expanding the corresponding `goto defend` into the
same explicit guard/item conditions reproduces that control flow and removes
the label. With the main G8 references, these sources still match every main
3,364 / 3,052 / 2,360 byte. No target-dependent macros, artificial frame locals,
register pins, padding or binary edits are used.

ChooseActorCombatItem at 800d0e58..800d0e60 is exactly `jr ra` with a zero
return in its delay slot. The melee callers identify its role and retained
short argument. Its separate trial C body therefore returns zero without
inventory selection or RNG calls. This is original trial behavior, not an
unimplemented substitute. Direct GetActorItemInput calls still execute normally;
failed combat-item choices retain the controllers' original attack/guard
fallbacks. The chase binding at 800ceaf4 is reviewed from their calls; the
432-byte original chase implementation remains outside exact-C ownership.

`tools/check_trial_combat.py` extends the existing trial AI machine and reuses
the main heavy/blade/unarmed case generators. All thirty-four declared module
units compile independently at relocated addresses. The 4,661 passing checks
comprise 1,062 heavy, 1,445 blade and 1,364 unarmed cases, seventy direct empty
chooser calls and 720 carried dispatch ticks. They preserve signed frame
remainders, byte timer wrap, attack/guard cones, character-specific choices,
animation gating, cached versus actor motion/rotation, aliased versus separate
thinking, forced-input precedence and actual combo/command/item operations.
Every rand entry and final seed are checked against the retail LCG, including
the reduced draw counts when the trial chooser does nothing.

Main chooser odds are not imposed on the trial module. Main item-choice trap
rows instead verify zero item choice and normal continuation. Explicit trial
cases check attack fallback after choice three, defense after choice one and
unarmed disengagement after choice two. The blade modulo trap for difficulty
-1 remains at 800d1b64 (entry +d04), with the corresponding relocated trap
checked independently. Carried rows execute the actual ThinkActorCombat wrapper
and all six weapon-table slots, preserving pad feedback, input timers, RNG and
combat phase across sixty updates per slot and thinking-layout combination.

Owned actor/brain/target/weapon/attack records and guards, module state, separate
motion/rotation, command selection, helper order and returning saved registers,
SP and GP agree between retail, rebuilt and independent source. Chase, steering,
combo, commands, item selection and RNG execute; action and voice changes remain
supplied boundaries. These are instruction fixtures and do not establish
ordinary play, resource construction or presentation/device behavior.

The existing 3,864 main melee, 2,406 trial AI, 930 input and 1,439 route checks
pass. All thirteen images compare exactly; 29 tool tests and 202-file Python
lint/format checks pass. Trial data coverage increases by four bodies and
9,052 bytes to 38 C bodies / 21,568 text bytes / 34 units, plus six read-only
bytes. Its inventory has forty reviewed of fifty provisional entries (38 exact,
two drafts), ten candidates, no gaps/conflicting extents and eighteen external
call targets. Global exact C totals are 630 image-local bodies / 348,004 text
bytes / 479 units. Main coverage is unchanged; no original assets, binaries,
generated analysis or RAM captures are committed.

## Trial perception, corpse variants and retained empty entries

Starting at local `cd2de49`, the main nonmatching sight, chase, victory,
corpse-notice and corpse-reaction sources provide the reviewed algorithms.
`../tenchu-decomp/src/trial.exe/THINK.C::register_character_death` at unchanged
revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8` was consulted read-only.
T1 uses different witness, range, passage and reaction policies; its code is
not imported here. All T2 names, calls and differences below are checked against
the existing JP executable/module identities, not T1 debug-name assumptions.

CheckActorSight at 800ce1d0..800ce900 (1,840 bytes), GetActorChaseInput at
800ceaf4..800ceca4 (432) and ThinkActorVictory at 800cf4b8..800cf618 (352)
reuse the main drafts unchanged with the trial bindings and G0 profile. They
produce the correct text extents. Only stack offsets differ: 37 instructions
for sight (120-byte original frame, 104-byte C frame), fourteen for chase
(48 versus 40) and six for victory (32 versus 24). They remain outside exact-C
coverage; no padding or compiler-only locals were introduced.

ThinkActorCorpse at 800d076c..800d0a30 has a separate complete 708-byte draft.
Original calls and stores establish two trial changes: category 10 alone
suppresses the arrival alert, and arrival or the signed 300-tick timeout always
installs ThinkActorLookAround. The main kind-6a..6e exemption and random choice
between looking and wandering are absent. Phase-one turn selection still consumes
rand before 1024/turn+1, including its original divide-by-zero trap at 800d09e0.
Movement/forward gating, wrapped horizontal squared distance, full home VECTOR
publication and byte input retention are preserved. Twenty-one instructions
differ only by the S0/S1 allocation; arithmetic, calls and branches match. An
early-return spelling reduced those to six epilogue-scheduling differences but
did not produce an exact body, so the clearer main-derived draft is retained.

NoticeCurrentActorCorpse at 800cfc7c..800d010c removes both main kind-6a..6e
filters, for the corpse and observer. Its signed scan is at 800d9a14, verified
by the original increment/remainder/load/store sequence; the actor count remains
at 80083db6. Remaining gates, three-axis wrapped distance, half-height eye,
signed-short ray scaling, alert-before-voice order, marked flags, full chase
VECTOR and six timer/state reset bytes share the main algorithm. The draft
compiles to 1,156 against 1,168 bytes, with 64 versus 96 stack bytes, the original
extra S1 save/initialization/restore and scheduling differences unresolved.
The original zero-count trap at 800cfcf4 occurs before publishing the scan index;
the independently linked draft preserves that behavior at its shifted trap.

Input dispatch at 800ccd98 calls ThinkActorConfusion at 800d0bb4, whose entire
original body is `jr ra` plus a zero return in its delay slot. It now has exact
C. Four further retained bodies at 800cf630, 800cf638, 800d0490 and 800d0bbc
have the same complete eight-byte structure. An aligned direct J/JAL and literal
pointer search over TRIAL.EXE and trial/datamng, mapmake and menulay found no
references to those four. They retain address-based names and explicitly unknown
semantic roles, following the existing main func_80034838 convention. They
are not assigned guessed bait/restoration behavior merely from neighboring code.

`tools/check_trial_perception.py` extends the existing trial AI machine and
independently compiles all 38 exact module units plus the five complete drafts.
Source extents and the high-RAM reservation are checked. Main sight, notice and
alert fixtures now expose their unchanged owned row generators for reuse.
The 1,404 passing cases comprise 243 sight rows, 88 notice rows, 227 reaction
rows, 540 victory rows, 96 chase rows, 120 empty-entry calls and ninety carried
victory ticks. They include signed heights, 32-tick sight scheduling, cover
return narrowing, distinct argument/current/player actors, short ray scaling,
scan wrap and zero-count traps, removed category exemptions, deterministic idle
selection, retained home padding, byte timer wrap and the SDK direction trap.

Retail, rebuilt and independent source agree on full owned records/guards,
module state, helper order, ray arguments, RNG, terrain cache clearing and
returning saved registers/SP/GP. Direction, bounded SDK distance, chase steering,
alerts and RNG execute; nearby cover, terrain ray results, action and voice
requests remain supplied. Carried victory keeps its timer, RNG and phases across
ninety calls and reaches its terminal phase. These are owned instruction fixtures,
not ordinary-play, actual terrain/resource integration or rendering evidence.

The unchanged main checks pass 243 sight, 164 bait setup/restore, 72 discovery
and 1,290 alert-program/combo cases. Existing trial AI and input checks pass
2,406 and 930 cases. All thirteen images compare exactly; 29 tool tests and
203-file Python lint/format checks pass. The current fifty trial data-overlay
boundaries all have reviewed source: 43 exact bodies and seven drafts spanning
the identified 32,712-byte text region, with four names unresolved. No gaps or
extent conflicts remain in this inventory; eighteen call targets are external.
Exact module C is 21,608 text bytes / 38 units plus six read-only bytes. Global
totals are 635 image-local bodies / 348,044 text bytes / 483 units. Main coverage,
its drafts, module data ownership and the complete-game goal remain separate.

## Shared trial controller and file engine

Starting at local `fd2fa08`, twelve unchanged `src/game.exe/` C units now also
rebuild TRIAL.EXE. Their prior T2/T1 provenance remains recorded above. Candidate
search uses the existing relocation-aware comparison derived from the read-only
`../tenchu-decomp` tools at `78c1d9725`: only actual J26, HI16, LO16 and GP
relocation operands may vary. Fixed instructions, branches, field offsets,
function extents, inferred call/data bindings and complete rebuilt bytes agree.
No sibling repository, source arithmetic, instruction stream or compiler profile
was changed. The new image-local coverage is nineteen bodies / 4,296 text bytes.

| Existing source unit | Trial start | Text bytes | Bodies |
| --- | --- | ---: | ---: |
| `cleanup.c` | `80014cac` | 148 | 1 |
| `file_load.c` | `800154e8` | 252 | 3 |
| `file_pack.c` | `800155e4` | 380 | 1 |
| `file_poll.c` | `80015998` | 372 | 1 |
| `file_hash.c` | `80015b0c` | 184 | 1 |
| `pointer_bundle.c` | `80016128` | 152 | 2 |
| `pad_control.c` | `800161c0` | 380 | 2 |
| `pad_read.c` | `8001633c` | 1,160 | 1 |
| `pad_reset.c` | `800167c4` | 208 | 1 |
| `pad_input.c` | `80016894` | 256 | 1 |
| `pad_history.c` | `80016994` | 676 | 3 |
| `pad_vibration.c` | `80016c38` | 128 | 2 |

The pad dispatch table at 80012088 owns seven relocated words / 28 bytes,
independently checked against the original targets and linked at a separate
address in the fixture. Pad storage is at 80088c60, command-table pointer at
800841b8, mapping at 80083a9c, vibration ticks at 80083a94 and alignment state
at 80083a98. The SDK body at 8006f320 explicitly reads/clears 800838ec; the
fixture runs these instructions. RNG seed storage is the previously verified
800cbe38. Cleanup count/table are at 80083a48/800843c8. File state/buffer/fixed
ownership are at 80083a6c/80083a70/80083a74, sector counts at 80083a80/80083a84,
pack pointer/size at 80083a64/80083a68 and the disc record at 80088c50.
Existing bindings from actor and module-loading callers agree with these values.

`tools/check_pad.py` and selected `tools/check_files.py` cases now accept explicit
target bindings while retaining main defaults and expectations. The trial checker
uses the existing `TrialMachine` and independent source linker. The complete
59-unit executable source set fits the checked high-RAM reservation. Pad setup's
same-unit StopPadControl callback is expected at its independent source address;
the stored pointer is checked directly, not silently normalized to the original.
Actual SDK strings/uppercase/formatting, RNG, sector-to-BCD conversion and pad
update-flag consumption execute. Pad/CD transport, FindDiscFile/LoadDiscFile,
SystemOut and allocator entry results are supplied boundaries. Allocation tests
verify calls, pointer publication and ownership flags, not allocator internals.

The 1,310 passing owned cases comprise 905 pad cases (517 input, eight history,
31 vibration, 342 port states and seven lifecycle), 333 hashes, seven pack lookups,
three cleanup registrations, 35 read-poll transitions, ten pointer-bundle cases
and seventeen initialization/load/existence cases. Command recognition/injection
is checked in addition to the eight counted history rows. Cases preserve all
256 analog values, signed state narrowing, shared pad-update flag consumption,
mode/actuator retries, history timeout/wrap, case-insensitive names and SDK
high-byte classification, temporary path splitting/restoration, duplicate cleanup
without RNG reseeding, pointer wrap and repeated bundle relocation, signed free
markers, pack-first lookup, negative lookup retries and formatted missing-file
publication. Two twelve-call sequences carry read state through seek failure,
read error, retries, completion and idle with fixed/allocated ownership. Supplied
allocation results are used in order, and completion clears the fixed flag.
Retail, rebuilt and independently linked C agree on owned state/guards, arguments,
helper order, return values and saved registers/SP/GP. This is not hardware,
ordinary-play or complete-game evidence.

The existing main pad and file fixtures remain passing, along with 1,905 trial
engine, 892 actor and 1,103 actor-update cases using the enlarged independent
source set. All thirteen image comparisons, 29 tool tests and 204-file Python
lint/format checks pass. TRIAL.EXE reaches 83 C bodies / 33,600 text bytes /
59 units plus 318 read-only bytes. Global exact coverage is 654 image-local
bodies / 352,340 text bytes / 495 units; main game and overlay drafts are unchanged.

## Trial allocator, models, sprites and color variants

Starting at local `52bf9f1`, the existing main allocator and model/sprite sources
supply reviewed algorithms. Their original T2/T1 provenance remains above. The
read-only T1 relocation comparison tools at `78c1d9725` again provide candidate
matching; original trial instructions/callers, verified data addresses and full
byte comparisons determine identity. No T1 architecture or behavior is substituted.

The complete five-function allocator at 800146c0..80014cac differs from the main
body only in its fixed arena/capacity and relocated calls/GP references. Trial
initializes 483fe words at 800db000; main initializes 2ebfe words at 80141000.
Both arenas end at 801fc000, including the initial eight-byte block header.
LastAllocation is at trial GP 80083a44, memcpy at 80071d10 and the exhaustion
message at 80012000. The verified algorithm moved unchanged into
`src/shared/memory.inc`; each image's `memory.c` declares its two constants and
includes that body. This keeps fixed arena geometry explicit without duplicating
allocation, resize, free, largest-extent and compaction logic. Both images still
match all 1,516 allocator bytes. No source-level compiler padding or instruction
patching was introduced.

Six other existing main units are reused unchanged: `sprite.c` at 80017df8
(324 bytes / three bodies), `model_coordinates.c` at 80018520 (196 / three),
`model_project.c` at 800185e4 (372 / two), `model_create.c` at 80018758 (540 / one),
`model_draw.c` at 80018974 (572 / one) and `model_free.c` at 80018bb0 (32 / one).
Model freeing has several identical wrapper candidates; the resource caller at
8001c668 invokes CreateModelInstance, saves its result and passes that exact
pointer to 80018bb0 at 8001c674. Later model-array cleanup calls corroborate it.
The sprite free at 80017f1c belongs to the distinct sprite unit. The seven-entry
draw switch at 80012114 adds 28 exact C-generated bytes, verified entry-by-entry
and independently relocated along with the draw body.

Verified model/color bindings include ModelColorTables at 80077270, its backup
at 800b7e20, CurrentModelColors at 80084218, effect state at 80083ac0, draw mode/
bias at 80083ad0/80083ad2 and projected storage at 800b5e20. GsInitCoordinate2
at 800652a0 reads its SDK identity matrix at 800ca770; GsGetWorkBase at 80066350
reads 800ca848. These SDK storage addresses come from their actual load sequences.
The C wrappers call the verified trial rotations at 80062970 and 80062c00.

SetModelColorEffect at 800182e4..800183ec has a separate complete trial draft.
It adds 32 to the blue byte with wrap, substitutes 255 only for a resulting zero,
retains the low sixteen bits and duplicates the transformed first bank into the
second. This differs from the main cap of 247. Repeated identical mode requests
leave data alone; another nonzero mode saves/transforms the current state, and
zero restores the last backup. The source retains the original signed address
comparison in its table walk. At the correct 264-byte extent, only four
constant/address setup instructions at +54..+60 (hex) are reordered. Readable
index-loop, pointer-loop and branch variants were explored; none matched exactly,
and no artificial locals, register bindings or instruction edits were used.

SetModelColors at 800183ec..80018520 reuses
`nonmatching/game.exe/model_color_table.c`: two RGB entries per signed-short
iteration, grayscale fallback, complete two-bank backup and current-bank return.
The 308-byte original retains a 32-byte frame; the 292-byte draft has frame,
register and scheduling differences. These two reviewed source bodies are listed
in the partial trial inventory but excluded from all exact-C counts.

`tools/check_trial_models.py` uses the existing allocator/model/projection fixtures
with explicit trial bindings, plus the existing sprite row generator. The allocator
helpers retain main defaults for all existing callers. Fixture RGB scratch moves
from 80180000 to 80170000 so it cannot overwrite independently linked trial code.
The trial machine can execute actual coordinate C; its older motion fixtures
still retain the already-declared publication boundary. All 66 exact units and
the two color drafts are independently linked, with fixed extent/reservation
checks. Actual allocator, SDK memset/memcpy, coordinates/rotations, texture-page
calculation and work-base access execute. SDK matrix/projection and polygon/sprite
submission are supplied by the existing draw fixture, which checks their arguments
and publication order rather than claiming GTE/rasterization correctness.

The 339 owned cases include 32 allocator release/query/allocation/resize/compaction
rows, thirteen color transitions, six carried color steps with every blue value,
eighteen coordinate rows, sixteen model construction/release rows, fifteen sprite
construction rows, 38 projection gates, 21 projected sprites, 132 draw-dispatch
rows and 48 carried model lifetime operations. They preserve unsigned byte-size
rounding, split slack, invalid/interior/repeated frees, overlapping downward copy,
null/zero resizing, both rotation orders, untouched coordinate fields, parent/
child links, shared header relocation, lazy grayscale, signed size/priority fields,
viewport/depth boundaries, packet budget wrap and mode-specific color/bias state.
Eight cycles create two models from one retained header, draw both, alternate
release order and recover one coalesced free extent. Owned state, guards, helper
order, return values and saved registers/SP/GP agree across retail, rebuilt and
independent source. This establishes no hardware rendering or ordinary play.

Main allocator/model/drawing/graphics/file fixtures pass unchanged expectations.
Existing trial engine, actor and I/O checks pass 1,905, 892 and 1,310 cases.
All thirteen image comparisons, 29 tool tests and 205-file Python lint/format
checks pass. New exact coverage is sixteen bodies / 3,552 text bytes / seven
units and 28 read-only bytes. TRIAL.EXE reaches 99 exact C bodies / 37,152 text
bytes / 66 units plus 346 read-only bytes, with two separate drafts. Global
exact C is 670 image-local bodies / 355,892 text bytes / 502 units. Main and
overlay coverage remain unchanged, and complete image/data/SDK/play audits remain open.

## Main source-boundary and reference audit

At `6f7f43b`, all 37 files under `nonmatching/game.exe/` already held complete
reviewed C bodies, but only DebugMenu had a reviewed inventory row. The other
36 now have explicit source paths and nonmatching status in
`reference/game-functions.tsv`. Existing `config/game.exe.symbols.ld` bindings,
fixture entry constants, original entry/return boundaries and prior source
provenance establish their identities; no new matching functions are claimed.
The 520 current game-region rows partition into 477 C bodies owned by matching
units, six assembly bodies and 37 drafts. The spim-only inventory and
`../tenchu-shinobi-gaisen-pc/private/tenchu2-campaign-20261108/jp-current-functions.tsv`
produce identical reviewed game boundaries. The original spim proposal at
80014acc spans 1,048 bytes; reviewed SystemOut occupies 36 and DebugMenu begins
at 80014af0 for 1,012. The raw proposal remains an extent conflict in reports.

`tools/inventory.py` now records containing bodies and declared source owners
without deleting unresolved-reference rows. It only assigns a source owner when
the entire four-byte pointer fits the declared data span, and only marks a
same-unit target when that unit has text containing the target. The regression
case keeps external calls, cross-unit pointers, data-only owners, partial trailing
words and body-end boundaries distinct. The units manifest hash joins the other
metadata input hashes; these annotations do not independently prove byte matches.

For the default main inventory, 329 interior targets occupy 827 words outside
text. Of these, 226 targets / 534 words land in reviewed game bodies. Exactly
473 words are declared C rodata in the same matching source unit as their target.
The remaining 61 words are the original attack table at 8001270c (23 entries,
14 distinct targets) and hurt table at 8001276c (38 entries, eleven targets).
Attack bounds its index by 23 at 8002a994, loads the table at 8002a99c..8002a9ac
and jumps at 8002a9b4. Hurt bounds by 38 at 8002ba90 and dispatches through
8002ba98..8002bab0. Every table target lies strictly inside its reviewed body;
these are switch labels, not unidentified function entries. The draft tables
remain outside exact-C data ownership. The other 103 targets / 293 words are
in provisional SDK windows and remain unaudited.

All 26 in-text call targets without default spim entries are in the SDK region;
the existing Ghidra export proposes entries for each. The ten external targets
are 800d0668/800d07ac/800d088c/800d0914 (movie), 800d0c60/800d0c90/800d1fa8
(mission data), 800d12cc (events), and 800d0dd0/800d0df8 (movie SDK). The first
eight retain their existing source/caller evidence. In StUnSetRing at 800670c0,
the branch testing 80085dd0 against one calls 800d0df8 and 800d0dd0 with null
arguments at 800670e4/800670ec. The actual movie-module body at 800d0df8 passes
channel three and the callback to 8006ad20, identically to the main fallback at
80069a80. The body at 800d0dd0 exchanges the callback word at 800e3934 and
returns its old value; the other branch uses main callback exchange 800696a0.
These references belong to module SDK code, with semantic SDK naming and
runtime reachability still requiring the separate SDK/integration audit.

The broader inventory has the same 520 game entries but 941 provisional SDK
entries, 281 SDK extent conflicts and 110 SDK gaps. Neither automatic SDK count
is a completion denominator. All thirteen images still compare byte-exactly;
thirty tool tests and 205-file Python lint/format checks pass. Exact C remains
670 image-local bodies / 355,892 text bytes / 502 units. No source algorithm,
SDK recovery or ordinary-play coverage is added by this metadata audit.

## Trial sound banks, stereo effects and XA engine

The main sources at `f5894c7` supply thirteen trial bodies in ten unchanged units:
`audio_init.c` (80016cb8, 152 bytes / two bodies), `audio_volume.c` (80016d50,
56), `audio_effect_volume.c` (80016d88, 80), `audio_reverb.c` (80016dd8, 96),
`audio_play.c` (80016fc4, 392), `xa_archive.c` (8001714c, 204), `xa_play.c`
(80017218, 400), `xa_update.c` (800173a8, 500), `xa_control.c` (8001759c,
212 / three) and `xa_level.c` (80017670, 156). All 2,248 fixed text bytes match
after the named trial relocations. Exact target builds also verify every call,
global access and instruction. Prior main/T1 source provenance remains as recorded
above; no sibling repository is modified. The earlier verified actor-voice/sound
callers already reference the trial PlaySoundEffect entry at 80016fc4.

The separate trial LoadMissionSound at 80016e38..80016fc4 is 396 bytes versus
main's 480. Full instruction review shows the same mute/close/release, mono/stereo
selection, character/menu path choice, load/open, unsigned program-count sizing,
sample transfer, resize and VSync/volume restoration. The campaign map-reverb
switch is absent. The algorithm now resides once in `src/shared/audio_bank.inc`,
with the main wrapper enabling CAMPAIGN_SOUND_REVERB and the trial wrapper omitting
it. Both compile exactly at their original extents; no unexplained padding, fake
local state or instruction edits are introduced. Trial strings at 800120a4,
800120b0, 800120c8, 800120d8 and 800120f0 independently confirm menu format/path,
character/map format, `o:\cdimage\trial\sound\` and the no-buffer error. The
character-prefix array is at 80083ab0; the fixture uses its existing owned RAT
values rather than committing an original asset.

Trial SoundBankData is 80083aa8, SoundEffectNote/NextSoundVoice are 80083aac/ae,
and SoundEffectBank/Level are 800841c0/c2. Program cooldown ticks are at 80088cf8
and decoded samples at 80088d38. XA reset/position, start/end sectors, playing
track, offset, state, table and archive position occupy the reviewed fields at
800841c8..800841ec. Exact caller relocations establish the SDK bindings; existing
pad/file/geometry references agree where shared. The XA switch at 80012100 is
twenty bytes: all five target words retain their exact within-function offsets
and relocate with the independently linked update unit.

`tools/check_trial_audio.py` reuses the existing main sound-effect, bank and XA
fixtures with explicit target dictionaries and trial GP 80083a44. Main defaults
and expectations remain intact. The checked-call helper now compares the machine's
declared GP rather than an embedded main constant. Sound playback checks own
their note/voice, bank/level, tick and program-timestamp spans with guards. XA
track/path scratch moves to 80170000/80171000 to avoid independent trial code.
All 77 trial units independently link inside the existing bounded reservation;
the source callback identity is checked when setup registers its own shutdown.

The 2,416 cases cover all 256 sound codes at cooldown ages 29/30, signed tick
wrap, extreme volumes/angles, voice-slot wrap and short SDK results; all volume
fallback/zero-keyoff and bank-presence/reverb gates; menu/trial paths, signed
character/map values, 0..128 VAB programs, failed SPU opens and live callback
mutations; and carried load/mute/release/shutdown ownership. XA rows retain the
original search-failure sentinel, retry loops, duplicate/terminal track policy,
BCD/doubled sector arithmetic, filter/mode setup, seek error/retry, first-position
gate, repeat versus stop, callback-time state changes and the four-byte reply
copy including its adjacent stack byte. Nineteen carried playback operations
span archive/play/seek error/retry/resume/end/idle. Decoded-signal rows check both
buffer halves, exact sparse sample-read order, signed extremes, truncation and
the 99 cap. Counts are 620 sound, 234 bank and 1,562 XA cases.

Actual allocator, SDK formatting, sine and CD-position arithmetic execute. File
contents, SPU key/volume/bank/decode operations, CD transport/search and callback
registration are supplied, with their arguments and publication order checked.
Retail, rebuilt and independent C agree in owned state/guards, boundary-time
state, callback identity and returning saved registers/SP/GP. No audible playback,
device timing or ordinary-play claim follows. Main audio/bank/XA and AI checks
pass, as do trial engine/actor/I/O/model suites with 1,905/892/1,310/339 cases.
All thirteen full-image comparisons, thirty tool tests and 206-file Python checks
pass. New coverage is fourteen bodies / 2,644 text bytes / eleven units plus
twenty read-only bytes. Trial totals are 113 bodies / 39,796 text bytes / 77 units
plus 366 read-only bytes; global exact C is 684 bodies / 358,536 text bytes /
513 units. Main and overlay matching coverage is unchanged; complete boundaries,
remaining images, SDK/data ownership and runtime validation remain open.

## Trial presentation, TIM/background resources and ordering compaction

Seven existing main C units at `ae31702` have unique verified trial counterparts:
`loading_screen.c` at 80014d40 (308 bytes), `graphics_init.c` at 8001770c (292),
`present_frame.c` at 80017830 (580), `drawing_buffer.c` at 80017a74 (316),
`image_load.c` at 80017bb0 (412), `image_bundle.c` at 80017d4c (172), and
`background.c` at 80017f3c (936 / three bodies). Background drawing/release are
80018260/80018288 with 40/92-byte extents. All nine source bodies are reused
unchanged. Their existing main/T1 provenance remains applicable; instruction
comparison and exact trial linking establish the trial field/call/global bindings,
rather than assuming names from binary ordering or unavailable T2 debug symbols.

Both trial presentation callers reference CompactOrderingTable at 80018bd0.
Full inspection of its 27 instructions agrees with the main handwritten source
`src/game.exe/ordering_compact.s`; only the CurrentOrderingTable address setup
changes to 8008420c. The 108-byte source body is declared as assembly, outside
all C totals. Its low-24-bit DMA walk retains count bytes, tests them as signed
high words (128..255 do not anchor links), and leaves the final empty tail intact.
No compiler-generated body or machine-code padding substitutes for this source.

Verified trial graphics bindings include RGB/defer/presentation flags at
80083ab8..80083abe, phase/lateness at 800841f0/f4, used packet bytes/page at
80084200/04, current OT/work buffer at 8008420c/10, LoadedImage at 80089d38,
OrderingTables at 80089d58, view at 80089d80, tags at 80089de0 and packets at
8008de20. Initialization retains 2,064-tag page spacing and clears only the
first 2,048-tag table. The SDK work getter/setter at 80066340/50 access 800ca848;
SetVideoMode at 8005daf0 accesses 8007c8e4. GsClearOt at 80065d50 publishes its
descriptor and calls the low-level fill at 8005ee08. These storage/helper addresses
come from actual instructions, not a presumed offset between executable layouts.

`tools/check_trial_graphics.py` reuses the existing main TIM/palette, sprite,
loading, background, initialization, presentation and DMA-chain fixtures. Explicit
target dictionaries retain all main defaults, including allocator-only subclasses
that construct their own expected heap. GPU boundaries resolve to independently
linked entries when the checked caller has been relocated. The fixture compiler
now accepts declared assembly, applies existing source-kind validation, and sends
it directly to the assembler. All 84 C units and the compactor independently link
within the bounded trial fixture reservation; the graphics suite executes the
relocated compactor rather than redirecting it back to retail code.

The 1,631 cases comprise 48 TIM/palette, fifteen sprite, six bundle, two loading
screens, 78 background, 1,365 frame-policy, twenty presentation-callback, twenty
initialization-default, six initialization-callback, ten initialized-frame,
eighteen compaction/SDK-descriptor, 21 carried late-frame and 22 DMA-chain rows.
Checks retain palette blend-bit mutation rules and untouched descriptor fields,
deferred-sync ownership, pointer-bundle relocation/release, nine-slice loading
geometry, background signed dimensions/texture cells/four-allocation lifetime,
eight allocation-failure boundaries, live allocator/SDK/free mutations, packet
overflow, signed interval/phase/tick arithmetic, pending-read timing branches,
the seven-step late-frame schedule, callback-time page/OT changes and graphics
reinitialization. DMA cases cover cached and uncached address aliases, repeated packet
slots, empty tails and signed high count bytes; guards, payload and descriptor
ownership are compared alongside retained registers.

Actual allocator, SDK TIM parsing, GetTPage/GetClut, video-mode storage, memset,
work-pointer access, GsClearOt descriptor setup and handwritten compaction execute.
GPU submission, low-level tag filling, VSync, graph/view/projection/font setup
and file contents remain supplied boundaries. Retail, rebuilt and independent
sources agree in state, guard bytes, call order and returning ABI. This does not
prove pixels, DMA/device timing or ordinary play. Main graphics/background/
presentation/initialization/ordering suites pass, as do file-pack, actor-layout,
mission-loading/failure and effect-resource regressions. Trial engine/model/audio
checks pass 1,905/339/2,416 cases with the expanded source set.

All thirteen full-image comparisons, thirty tool tests and 207-file Python checks
pass. New coverage is nine C bodies / 3,016 text bytes / seven C units and one
separate 108-byte assembly body. Trial totals are 122 C functions / 42,812 text
bytes / 84 C units plus 366 read-only bytes, one assembly function and two
nonmatching color drafts. Its 125 reviewed entries remain a partial census.
Global exact C is 693 image-local bodies / 361,552 text bytes / 520 units;
main and overlay matching counts are unchanged. Complete boundary/data/SDK,
remaining-image and ordinary-play work remains open.


## Trial effect pool, dispatch and animated textures

Six main source units at `b82cf25` have verified trial counterparts:
`effect_reset.c` at 8002f40c (32 bytes), `effect_pool.c` at 8002f564 (376 / four
functions), `texture_effect.c` at 80030408 (224 / four functions),
`texture_animation.c` at 800304e8 (312), `texture_scroll_init.c` at 80030620
(248), and `texture_scroll.c` at 80030718 (1,072). All twelve bodies reuse the
existing main C unchanged. Their original independent reconstruction, read-only
PC research, T1 PsyQ headers and scratchpad-macro provenance remain those in
“Shared effect-pool ownership”, “Mission effect selection and dispatch” and
“Complete texture animation and water-scroll callbacks” above. No sibling source,
asset, decompiler output or architecture is newly imported.

Relocation-only comparison preserves every fixed instruction and verifies trial
J26/HI16/LO16/GP references against the declared symbols. The short reset wrapper
has six syntactic candidates; 8002f40c specifically calls the independently matched
ResetEffects at 8002f564 and is called with a signed map argument at 8004b6cc.
The original initializer at 8002ed18 also calls this pool reset. Names are verified
descriptive identities, not absent T2 debug symbols. The pool's actual bindings
are storage/cursor at 80084278/7c, list at 800b9750, pointer slots at 800b9850,
weather flag at 80083df6, draw callback at 80084284 and after callback at 8008428c.
The SDK memset at 80071d50 executes unchanged.

Trial DrawEffects is 8002f444..8002f564, called at 80049d28. Original instructions
and handler table 80079328 establish the linked-list and scratchpad dispatch.
The main 304-byte function includes a 16-byte map-argument/call sequence absent
from trial's 288 bytes. `src/shared/effect_dispatch.inc` holds the common algorithm;
the main wrapper enables CAMPAIGN_MAP_EFFECTS and the trial wrapper omits it.
Both compile exactly without padding, register pins or new inline assembly.
The two existing stack-switch pairs remain 48 reviewed inline instruction bytes
within C coverage. Empty entries at 8002f42c/34/3c remain raw, without speculative
semantic names. The trial table's indices 4/5/6 point to animation/initialization/
scroll, and index 14 to the empty effect. GameTick at 80084214 and FlameSprites
at 800b9a78 retain the fifth-template UV copy after effect/weather dispatch.

The texture callers independently resolve GsGetWorkBase/GsSetWorkBase at
80066350/40 and their 800ca848 work pointer, CurrentOrderingTable at 8008420c,
and SetDrawMove at 80061760. Instruction inspection verifies the latter's
six-word packet, zero-dimension length rule and rectangle/target writes. SDK
code remains outside source coverage. Default-profile exact trial linking verifies
all 2,552 new text bytes; this increment owns no new read-only or initialized data.

`tools/check_trial_effects.py` reuses the existing guarded pool, mutable-list,
packet, texture and ABI fixtures with explicit bindings. Main defaults remain
available, including packet observers borrowed by the map-model fixture. The
texture observer reads a physical rectangle pointer without folding scratchpad
addresses into RAM; this matters when actual callbacks execute under DrawEffects.
All 91 trial C units and the separate assembly compactor independently link in
80180000..8018e100, within the existing 64-KiB code reservation. Calls and texture
trap sites resolve to these linked bodies in the independent run.

The 2,786 cases include six pool resets; 139 lifetime steps; fifteen exhaustion
boundaries; three duplicate registrations; 64 constructor/reset rows; nine
removal lists; 288 mutable-list/weather callbacks; 970 animation returns and
28 division stops; 430 scroll returns and eighteen division stops; and 816 carried
construction/tick steps. Pool checks retain all 64 reset slots but only 62 active
allocations, first signed priority >= 4 eviction, recursive double clearing,
LIFO reuse, stale links, null-list stops and duplicate-registration corruption.
Texture removal retains the adjacent-node bug. Dispatch checks callback mutations,
skipped/removed nodes, signed weather flags, post-weather callback replacement,
normal/scratchpad stack ordering and the four flame frames. Animation/scroll
cases preserve byte timers and unchecked indices, halfword arithmetic, signed
remainder, zero-dimension packets and partial publication before traps.

Three carried sequences allocate real animation/scroll effects, retain the actual
fifteen-entry handler table, and each execute 270 DrawEffects ticks with scroll
intervals 0/1/255 and a tick counter crossing the signed boundary. Expected packet
bytes, work-pointer advancement, list/payload ownership and guards agree among
retail, rebuilt and independent C. Real reset/allocation/registration, dispatcher,
texture callbacks, SDK memset, move packets and work access execute. Only the
separate mutation cases supply effect/weather callback behavior. No GPU pixels,
hardware timing, saved trial input replay or ordinary-play evidence follows.

Main pool/map-dispatch, packet/screen/texture, map-model, water and sprite checks
pass. Trial engine and graphics regressions pass 1,905 and 1,631 cases with the
expanded independent source set. All thirteen full-image comparisons, thirty tool
tests and 208-file Python lint/format checks pass. These are instruction/state
checks; no new ordinary-play or GPU-output claim is made.

New coverage is thirteen C functions / 2,552 text bytes / seven units. Trial totals
are 135 C bodies / 45,364 text bytes / 91 units plus 366 read-only bytes, one
108-byte assembly body and two nonmatching color drafts. Its 138 reference entries
remain a partial inventory. Global exact C is 706 image-local bodies / 364,104
text bytes / 527 units; main and overlay counts are unchanged. Full image/SDK/data
ownership, remaining main matches and ordinary-play validation remain open.


## Trial effect resources, texture templates and screen blending

Seven existing main units at `1e8ae99` have verified trial counterparts:
`effect_init.c` at 8002ed18 (1,780 bytes), `effect_texture.c` at 8003680c
(964 / three bodies), `screen_blend.c` at 8002f6dc (1,216),
`screen_blend_prepare.c` at 8002fb9c (444), `screen_pattern_draw.c` at 8002fd58
(900), `screen_color.c` at 800300dc (324), and `screen_pattern.c` at 80030220
(488). All nine bodies reuse the reviewed main C unchanged. The texture builders
are 248/376/340 bytes at 8003680c/80036904/80036a7c. Only actual J26, HI16, LO16
and GP relocation operands differ; the declared trial links reproduce all fixed
instructions and target addresses. This increment owns no additional data bytes.
The main-source, read-only PC analysis and T1 PsyQ references remain those in
“Complete screen-effect packet generation” and “Effect resource initialization
and texture templates” above. No sibling repository or asset is changed/imported.

The original trial initializer is called at 80049a80. DrawScreenBlend is called
at 80029a6c; patterned blends at 80036310/80036368/8004b54c/8004b63c. No direct JAL
to DrawColorScreenBlend occurs in this image; its identity follows the complete
fixed instructions, verified dependencies and matching shared algorithm, without
a claim about ordinary reachability. InitEffects uses the string
`o:\cdimage\game\effect\effect.arc` at 80012808, preserving the shared game archive.
Its pending flag is 80083dec; the template block is 800b9950..800b9f74 with the
small-digit sprite separately at 800ba8a8. Blood-mask X/Y/CLUT are 80084280/82/88.
These bindings come from original accesses, including explosion/flame array
strides, archive slots and aliases, rather than an assumed uniform address shift.

Screen cells are 800b94d0, previous tick/pattern at 80083dfc/80083e00, and the six
framebuffer templates at 800b9c20/50/38/90/d0/e8. The verified shared Get/SetWorkBase
and CurrentOrderingTable bindings remain applicable. Trial SDK SetSprt is 80061720,
MargePrim is 800617c0 and SetDrawStp is 80061800. Instruction inspection confirms
primitive length/code initialization, the <=16-word merge limit, second-tag clear
and mask-enable command. ClampInt at 8002ec28 is the same nine-instruction wrapped
subtract/branch clamp as the main dependency; it remains raw, outside matching C
coverage. The SDK routines also remain outside matching source totals.

`tools/check_screen_effects.py` and `tools/check_effect_resources.py` now accept
explicit target dictionaries and independent sources. Existing main defaults,
including template helper imports in item/story/map-object fixtures, are retained.
Archive slots refer to named template symbols and explicit array offsets. Owned
resource ranges use their bound list/template/digit/flag addresses. Independent
observation resolves original entries to relocated source bodies; actual allocation,
bundle relocation, TIM parsing/loading, all three texture constructors, SetSprt
and pool reset execute. No replacement archive or source-derived success return
stands in for these routines. File acquisition and GPU upload/sync are supplied
with their arguments, palette bytes, pending/deferred state and order checked.

`tools/check_trial_screen.py` passes 1,585 retail/rebuilt/independent cases. They
include 22 pattern, 304 patterned-overlay, 210 color-overlay, 167 mask/framebuffer
and 720 template cases; eighteen two-initialization resource sequences; and 144
screen submissions interleaved after the 36 initializations. Texture cases cover
all eight mode/shift patterns used by the existing fixture, signed blend bits,
zero/extreme dimensions, retained sprite padding, UV wrap, quad clearing and
CLUT arithmetic. Resource sequences cover cleared/positive/negative pending flags,
both deferred-upload modes, three synthetic archive variants, exact selected-entry
order, pointer relocation, shared-template aliases, special rain/healing/water/
digit fields, release-before-screen initialization, all 64 pool slots, preserved
old pools and subsequent reuse of the freed archive. Main asset content is never
copied into the fixture or repository.

Screen cases preserve invalid-pattern no-writes with the caller's cache update,
all 64 cells and per-corner colors, signed argument narrowing, odd ordering depths,
mask/black-quad submission before the elapsed-time gate, signed tick subtraction
and the strict nine-tick cutoff, zero versus nonzero page selection, failed packet
merges and retained tag/UV fields. The carried draws append color and framebuffer
packets on both pages using initialized or deliberately retained templates, while
checking resource/heap guards, work advancement, DMA links, scratchpad ownership
and returning registers/SP/GP. These checks establish CPU state and submissions,
not GPU pixels, hardware timing or ordinary-play input replay.

Running the existing story-resource regression exposed a pre-existing constructor
mismatch between MotionMachine and ThinkingMachine. The latter now accepts and
forwards the explicit sqrt_address argument, leaving its default main SDK binding
unchanged. Story resources/motion and AI/input pass after this fixture-only repair;
item resources and map-object loading retain their template-helper behavior.

Main screen/resource and template-helper regressions pass. Trial effects, models,
engine and graphics pass 2,786 / 339 / 1,905 / 1,631 cases with the expanded
independent source set. All thirteen images compare exactly; thirty tool tests
and 209-file Python lint/format checks pass.

New exact coverage is nine functions / 6,116 text bytes / seven C units. Trial now
has 144 matching bodies / 51,480 text bytes / 98 C units plus 366 read-only bytes,
one separate 108-byte assembly body and two nonmatching color drafts. The partial
trial reference has 147 reviewed entries. All 99 independent source units occupy
80180000..8018fb00 within the existing 64-KiB reservation. Global exact C is 715
image-local bodies / 370,220 text bytes / 534 units; main and overlay counts remain
unchanged. Remaining code, SDK/data ownership, other images and ordinary play
remain open.


## Trial particles, weapon trails and primitive packets

Nine existing main units at `7a39a52` have exact trial counterparts, with unchanged
readable C: `weapon_trail.c` at 80030b48 (828 bytes / three functions),
`point_effect.c` at 80030e84 (64), `point_burst.c` at 80030ec4 (640 / two),
`point_draw.c` at 80031144 (780), `rectangle_create.c` at 80031450 (64),
`rectangle_burst.c` at 80031490 (436), `rectangle_draw.c` at 80031644 (580),
`effect_transform.c` at 80031888 (304 / two), and `gpu_packets.c` at 80036bd0
(2,136 / seven). These add nineteen functions / 5,832 text bytes. The original
main reconstruction and read-only PC/T1 provenance are recorded above under
“Weapon/projectile ribbon lifecycle and drawing”, “Point/rectangle updates and
effect transforms”, “Weighted and directed particle setup” and “Effect primitive
and texture-page submission”. No sibling repository is modified and no generated
decompiler output or game assets are imported.

Fixed instructions, field offsets and every named relocation reproduce the trial
image exactly. The point initializer has the same instruction shape as the
rectangle initializer; the complete 640-byte point/directed unit establishes
80030ec4, and the separately bound rectangle tables establish 80031490. Point
weights/shifts are 80079364/80079424; rectangle weights/shifts are
80079454/80079514. The whole 480-byte block equals main's block at 80083770 but
remains raw data outside source ownership. Point-initializer JAL sites are
8003112c, 800354ec, 800356bc, 800357b4 and 80035a04. No direct trial JAL to the
rectangle initializer was found; its reviewed identity is not a reachability
claim. The retail effect table's entry zero targets DrawWeaponTrail at 80030c0c.

The bound dependencies include WeaponTrailQuad at 800b9d50, DrawTexturedQuad at
80037120, ModelDepthLimit at 80084208, RotTransPers3 at 80062820, GsGetLs at
80066c40, GsSetLsMatrix at 80065310 and UpdateModelPart at 80018584. Actual SDK
rotation uses the already verified RotMatrixYXZ at 80062970. The thirty-six-byte
ClampInt and these SDK bodies remain raw dependencies. Trial rand at 80071d80
reads/writes 800cbe38 and performs the same low-word 41c64e6d/3039 recurrence;
the reused water fixture binds that seed explicitly. These newly registered
particle/trail bodies are deterministic; this increment makes no randomized
emitter recovery claim.

Existing pool, water, point, burst, trail and packet helpers accept target symbols,
GP and independently linked sources, retaining main defaults and existing private
replay entry points. Observers resolve relocated entries before recording calls;
original scalar expectations, aliasing order and supplied boundaries remain.
Trail calls now also check saved registers, SP and GP. The independent trial
source packer uses sixteen-byte rather than 256-byte spacing, retaining aligned
data and the explicit 64-KiB bound. All 108 declared source units fit at
80180000..8018e460 without moving owned fixture state. This fixture-only placement
does not change game image layout or coverage.

`tools/check_trial_particles.py` passes 2,725 retail/rebuilt/independent cases:
six constructors, 48 transforms, 240 particle updates, 192 weighted and 120
directed bursts, 48 trail samples, 240 decay/lifetime rows, six trail quad rows,
six real pool lifetimes, 756 primitive/alias cases, 845 texture-page cases,
54 consecutive submissions and 164 carried operations. Burst cases cover low-word
overflow, signed shifts, narrowing, table extremes, aliased origins/controls and
ignored direction fields. Particle cases retain padding integration, different
point/rectangle gravity orders, projection/depth gates and old-age removal.
Actual pool, clears, clamp, model-part update and SDK rotation execute; SDK
matrix composition/projection and final tile submission are supplied boundaries.

The carried cases perform two creations, 48 samples, two stops and 112 calls to
the actual DrawEffects, using the retail handler table and scratchpad stack.
Actual trail, allocator/list/removal, textured-quad writer and SDK work-pointer
instructions execute together. The existing retail trail boundary harness supplies
record/quad-state expectations; existing scalar packet expectations check actual
packet construction, retained template bytes, ordering links and work advancement.
Natural decay emits 264 packets and retires at tick 39. A separate owned forced
finished flag emits 198 and retires at tick 24; the removal observer verifies
final work publication before unlinking. The sequence retains pool reuse state,
checks input/template/global guards and signed tick wrap, continues empty-list
dispatch, and verifies scratchpad guards and returning ABI. These are CPU
instruction/state checks, without GPU pixel or ordinary-play claims.

Main water, point, burst, trail, pool, packet, quad/sprite, geometry, map-model and
screen regressions pass with the helper changes. Trial engine, actors, I/O,
models, audio, graphics, effects, screen/resources, AI, routes, perception,
combat, actor-update and input regressions pass with the revised source placement.
All thirteen images compare exactly; thirty tool tests and 210-file Python
lint/format checks pass.

Trial now has 163 exact C bodies / 57,312 text bytes / 107 C units, plus 366
read-only bytes, one separate 108-byte assembly body and two nonmatching drafts.
Its 166 reviewed reference entries remain a partial census. Global exact C is
734 image-local bodies / 376,052 text bytes / 543 units. Main coverage and drafts
are unchanged. Full SDK/data ownership, remaining images/boundaries and
ordinary-play validation remain open.


## Trial sprite motion, emitters and empty smoke callback

Nine main sources at `8e562cb` match trial unchanged: `sprite_effect.c` at
800319b8 (80 bytes), `sprite_draw.c` at 80031a08 (1,088), `movement_trail.c`
at 80031e48 (676), `smoke_spawn.c` at 800320ec (1,140), `sprite_dust.c` at
80032560 (544), `sprite_embers.c` at 80032788 (960), `flame_spawn.c` at
8003329c (200), `dispersing_spawn.c` at 80038f20 (416), and
`sprite_dispersing.c` at 800390c0 (964). Each contains one function. Fixed
instructions and all trial call/global relocations reproduce 6,068 text bytes.
The main-source and read-only PC/T1 provenance remains recorded above under
“Sprite dispatch, linear motion and embers”, “Smoke and dust sprite motion”,
“Healing, dispersing and sleep-gas sprite callbacks”, “Dust, smoke and sleep-gas
construction” and “Movement trails and complete healing construction”.
No sibling source or game asset is modified or newly imported.

The eight bytes at 80032780 are an empty `jr ra` / `nop` callback, bounded by
the complete dust and ember functions. The verified SpawnSmoke constructor
assigns this address to its large/fast smoke records; its descriptive identity
is therefore supported by an actual stored callback, despite having no direct
JAL. `src/trial.exe/sprite_smoke.c` preserves this empty body and compiles exactly.
Main's full smoke motion remains unchanged. DrawSpriteEffect is entry seven in
the retail trial handler table. SpawnMovementTrail has direct JAL callers at
800243b0, 8002b624, 8002be44 and 8002c8a4. No T2 debug names or ordinary-play
reachability of every constructor mode are asserted.

Dependencies retain the previously verified trial pool, RNG, geometry and model
bindings. SmokePuffSprite is 800b9a2c, FlameSprites 800b9a78, SmokeSprite
800b9d00, SmallSmokeSprite 800b9d88, BubbleSprite 800b9dd8,
WaterSplashSprite 800b9eb0 and DustSprite 800b9ed8. These are verified source
references and remain external data; this increment owns no new data bytes.
The actual rand at 80071d80 updates the seed at 800cbe38. GetMoveSpeed and SDK
sine/cosine execute with trial bindings. ProjectModelPoint at 800185e4 and
DrawSprite at 80017ef4 are supplied rendering boundaries in this fixture.

Existing sprite-motion and emitter expectations now accept explicit symbols,
GP and independent sources while retaining main/private-replay defaults. The
motion observer resolves relocated callbacks and BREAK sites by verified function
offsets. An explicit empty-motion set models the reviewed trial smoke body.
Stack-local model observations use physical addresses so the real scratchpad
dispatcher can run. Owned sprite images move from 80180008 to 80160008, keeping
their existing size/stride and guards separate from independent code. The 118
trial source units now occupy 80180000..8018fc50 within the checked 64-KiB
reservation; only 0x3b0 bytes remain. Future larger source batches need a verified
fixture placement or source-selection change before extending this reservation.

`tools/check_trial_sprites.py` passes 2,652 retail/rebuilt/independent cases:
three sprite allocations, 567 movement-trail constructions, 216 smoke cases,
189 flames, 189 dispersing clouds, 102 alias/unused-null boundaries, 1,243
motion returns, 22 division traps and 121 carried operations. Constructor checks
cover empty/61/62-record pools, recursive eviction and double clears, ordered
registration snapshots, full-word kinds, signed velocity narrowing, weather
gates, exact RNG entry seeds and draws, source fields erased by allocation,
and dispersing-cloud RNG for hidden particles. Actual pool, memset, emitters,
RNG and geometry helpers execute; no successful allocation is fabricated.

Motion checks retain pre/post-increment ages, signed wrap, zero/negative counts,
color narrowing, per-mode projection and scale order, frame timing, shared image
mutation, rotation retention, vertical integration, custom-callback expiry
changes and partial state at identified division traps. Actual model-part update,
SDK rotation, clamp, callback dispatch and list removal execute; projection and
final sprite submission remain explicit boundaries.

The carried sequence constructs nine mixed movement/dust/smoke/flame/dispersing
effects with real RNG and allocation, then runs 112 DrawEffects ticks through
the retail table and scratchpad stack. It checks 957 sprite submissions, every
owned payload/template/global byte, list/cursor state, input guards, signed tick
wrap, flame UV publication, scratchpad guards and returning ABI. At tick 95 only
the two empty-smoke records remain, with their complete constructor payloads
unchanged. Setting their last-particle ages to their lifetimes at tick 96 causes
normal dispatcher removal, including adjacent-list traversal, followed by empty
frames. The forced age change is an owned boundary case; no ordinary-play or
GPU pixel evidence is claimed.

Main sprite-motion/construction, quad, weather/drawing, blood construction, paper,
fragment, ambient and story-face/image/flame regressions pass. Trial engine,
actors, I/O, models, audio, graphics, effects, screen/resources, particles, AI,
routes, perception, combat, actor-update and input regressions pass with the
expanded independent source set. All thirteen images compare exactly; thirty
tool tests and 211-file Python lint/format checks pass.

New exact coverage is ten functions / 6,076 text bytes / ten C units. Trial
reaches 173 C bodies / 63,388 text bytes / 117 C units plus 366 read-only bytes,
one separate 108-byte assembly body and two nonmatching drafts. Its 176 reviewed
reference entries remain a partial census. Global exact C is 744 image-local
bodies / 382,128 text bytes / 553 units. Main coverage and remaining drafts are
unchanged; full source, SDK/data, other-image and ordinary-play work remains open.


## Independent trial source storage beyond the original RAM fixture reservation

At `977318f`, 118 trial source units occupied 80180000..8018fc50. Further engine
recovery would exceed the 64-KiB fixture reservation and overlap owned state.
`check_geometry.Machine.load_source` now provides a separate one-MiB test-code
arena at virtual 81000000 / physical 01000000, mapped only for an independent
machine that loads it. Original two-MiB RAM, heap, stack, scratchpad and fixture
state stay unchanged. The source set remains complete: every declared unit and
its declared rodata/sdata are linked, loaded and redirected as before, using the
existing compiler profile, original global bindings and GP. The current trial
extent is 81000000..8100fc50. This is instruction-fixture storage, not a game RAM
expansion or source/coverage change.

Common graphics, memory, motion, pad and system access helpers recognize the new
arena while retaining their previous RAM alias behavior elsewhere. CD boundary
parameter observations use the same address rule. Shared effect, texture/packet,
trail, resource, presentation/background and audio machines call the bounded
loader; all existing original-entry redirects and supplied callbacks remain.
Trial AI/module source and appended perception drafts use the arena. The route
initializer draft remains in its original RAM fixture slot, with intersection
checked against actual source spans rather than assuming every source ends below
the draft. Unit bounds and the full arena bound remain explicit.

`tools/tests/test_fixture_memory.py` adds three owned, asset-free cases. Synthetic
MIPS above the former 64-KiB limit loads source-local constants, reads original
GP-relative RAM, calls a RAM helper and restores SP/GP without changing the
corresponding low-RAM bytes. It checks source reads through KSEG aliases and
multiple loads, existing RAM-only code/alias behavior, and overflow rejection
before any mapping or writes. The existing trial suites pass with actual compiled
source at the new addresses, including rodata/sdata, indirect dispatch, scratchpad
handlers, callback mutations and division traps. Main geometry/motion/pad/file/
allocator/system/volume regressions pass with the shared access helpers.
All thirteen image comparisons pass; 33 tool tests and 212-file Python
lint/format checks pass.

No game code, constants, assets or decompiler output are imported by this change.
The existing main-source and sibling-research provenance remains applicable.
Coverage stays at 744 exact C image-local functions / 382,128 text bytes /
553 units. Full matching, SDK/data/other-image work and ordinary play remain open.


## Trial rain, snow, thunder and carried weather dispatch

Twelve functions / 2,688 text bytes in seven units now recover the contiguous
trial weather region 80035d54..800367d4. Six existing main units are shared
unchanged: rain drawing (804 bytes), rain reset (256), weather controls/thunder
(228), snow initialization/density (312), snow drawing (548) and snow reset
(224). Their fixed instructions and field offsets agree, with verified trial
call/global relocations. Original rain/snow calls at 80036164 and 800366a4
identify their respective resetters. Initializers publish the draw callbacks;
the existing trial dispatcher calls WeatherDraw and WeatherAfterUpdate. This
does not establish that an ordinary trial/editor route selects these routines.

The rain initializer/density unit at 80035d54..80035e90 is 316 bytes, versus
396 in the main executable. Both share `src/shared/rain_init.inc`: the int input
is copied to the halfword WeatherThunderMode, then reset to zero for density.
This source form matches both original register allocations and returning paths.
The earlier main-only short-input/separate-local declaration is replaced without
changing any emitted main bytes. Main rain selects UpdateThunder for positive
mode outside sequence kind 0x10. Trial omits those 80 instruction bytes and
always clears WeatherAfterUpdate, even for a positive requested mode. Snow
initialization still retains the previous callback. Density shifts/division
traps, partial payload initialization and allocation failure behavior are kept.

Verified trial globals are WeatherBlocks 80083df0, count/enabled/stride/mode at
80083df4/6/8/a, ThunderTime/Delay at 80083e08/a and draw/after callbacks at
80084284/c. Existing CameraReferenceView 80089d80, terrain cursor 80083ddc,
rain/snow templates 800b9b30/800b9b80, RNG seed 800cbe38 and heap 800db000 remain
the original bindings. No templates, original instructions or assets are embedded
in these sources. The shared main implementation and instruction fixtures are
from this repository at `6ab1c52`; the earlier weather sections retain the
read-only T1 SDK/algorithm and PC campaign/view provenance. No sibling changes
or additional imported implementation are involved.

`check_weather.py` and `check_weather_drawing.py` now accept image bindings/GP
and separately linked source, retaining their main defaults. All declared trial
units are independently compiled, loaded and redirected; observed boundaries
and arithmetic stops follow the relocated entries. Drawing observations support
both normal RAM and the actual scratchpad stack. The main checks still pass
112 initialization cases, 195 controls, 42 density stops, 10,317 thunder ticks,
112 resets and 858 drawing ticks plus two scale stops.

`check_trial_weather.py` applies all those cases to original, exact rebuilt and
independently linked trial C. Six carried sequences initialize rain or snow
with/without an existing thunder callback, then execute 160 actual DrawEffects
ticks each. Density reduction, four disabled ticks, re-enabling and final clear
preserve allocation, payloads and callback state. The expectations check 42,554
line/sprite submissions, six thunder flashes and two delayed sounds, all owned
weather/heap/template/global bytes, RNG and terrain-query order, flame UV updates,
scratchpad guards and returning ABI. Rain/snow callbacks use the scratchpad stack;
the thunder callback runs after the normal stack is restored. Trial rain suppresses
the prior callback while snow retains it. Total trial weather coverage is 12,628
cases/operations, including 960 dispatcher ticks and thirty initializer/control
operations. Another 320 drawing ticks and 10,240 thunder ticks carry state in the
reused cases. Actual allocation, RNG, resetters, movement, coordinate updates and
effect transforms execute. Terrain heights, matrix composition/projection, final
line/sprite drawing and thunder flash/audio are supplied. These are instruction
and state checks, without a GPU pixel, captured-weather or ordinary-play claim.

The full independent trial pack is now 125 units at 81000000..81010700, crossing
the former 64-KiB boundary without reducing source coverage. Trial reaches 185
exact C bodies / 66,076 text bytes / 124 C units, with 366 read-only bytes, one
separate 108-byte assembly body and two unchanged color drafts. The 188 reviewed
trial reference entries remain a partial census. Global exact C reaches 756
image-local functions / 384,816 text bytes / 560 units; main coverage and its
37 drafts are unchanged. Full source, SDK/data, other images and ordinary play
remain open.

All thirteen image comparisons pass. Main weather and drawing regressions pass,
as do trial engine, actors, I/O, models, audio, graphics, effects, screen/resources,
particles, sprites, AI, routes, perception, combat, actor-update and input with
the complete expanded source pack. Thirty-three tool tests and 213-file Python
lint/format checks pass.

## Trial blood, impact particles, pools and water surfaces

Twenty-one existing main C units now recover 12,324 text bytes in TRIAL.EXE.
Each candidate has identical fixed instructions and field offsets, verified
trial call/global relocations and an exact default-profile target build.
Sixteen blood/impact functions account for 9,104 bytes within 800339bc..80035d54:
construction and dispatch, airborne/wall/ground/water/submerged motion, pool
construction/drawing/placement, corpse-pool placement, broad/narrow impacts,
directional blood, hit blood and the complete blood emitter. The eight-byte
jr-ra/nop body at 80035804..8003580c remains unowned: proximity to the main's
SpawnFuseSparks position does not establish its identity. Five water functions
account for 3,220 bytes at 800376c8..8003835c: ripple construction/drawing/spawning,
spray and composite splashes. No C bodies are duplicated or changed in this batch.

The retained handler table binds slots 1/9/10/13 to point/blood/pool/ripple
drawing. Constructor priorities and handlers, direct reset/draw/emission calls,
terrain mode/material accesses and actual trial templates establish the
descriptive names. Existing bindings include the allocator/list/cursor, mask
coordinates/palette and effect templates. BloodPhase is 80083e04; VectorNormalS
is 8006214c, using the original SDK normalization body with the existing bounded
GTE operation hook. SDK code and the original descriptor/table bytes remain
outside the added C ownership. The main implementations and fixtures are reused
from this repository at `be55d12`; the earlier blood/surface/water sections retain
the read-only T1 SDK/algorithm and PC oracle/source provenance. No sibling code,
architecture, captures, maps, original instructions or assets are imported.

Existing water, surface, blood-motion and blood-construction fixtures now accept
image symbols/GP and complete independently linked source while retaining their
main defaults and private-record replay. Hooks and explicit stops follow the
relocated entries. Scalar expectations keep operation order, old-versus-new age
tests, repeated plane divisions, signed culling/depth arithmetic, padding, phase
updates, RNG ordering and live/aliased reads. Trial's nearby phase/weather guard
regions are owned together. Shared memory observations now preserve the actual
one-KiB scratchpad, in addition to source storage and existing RAM aliases. An
owned machine test executes a scratchpad store, observes it through physical/KSEG
addresses and proves that corresponding low RAM is unchanged; it adds no game
memory or runtime behavior.

`tools/check_trial_surfaces.py` runs original, exact rebuilt and independently
linked C. Reused cases comprise 480 water-construction/alias cases, 1,404 ripple
updates and four division stops, 205 pool-construction cases and 1,296 pool
updates, 1,425 blood updates and thirteen explicit stops, and 437 blood/impact
constructions plus six zero-speed stops. Another 180 corpse-pool cases reuse
the existing wrapper's signed-Y/padding edge grid with actual pool allocation,
placement, material and eviction logic; the posed model point and terrain result
are supplied. Every wrapper selects model part one, lowers Y by 1,024 with
original wrap and retains the full copied VECTOR padding.

Four carried sequences construct blood, pools, ripples, spray and directional
blood, then add blood/ripple effects after updates begin. Twenty-eight real spawns
and 1,320 actual DrawEffects ticks check 20,573 tile/sprite/quad submissions,
retail handler selection, scratchpad callback ABI, phase/RNG, all owned payloads,
templates/globals, flame UV publication, list/free-slot state and natural expiry.
The existing BloodOracle receives explicit terrain replies for wall, ground,
water and submerged contacts; every transition occurs and each sequence ends
with an empty list. Point, blood, pool and ripple handlers execute together.
The lower 512 scratchpad bytes and restored caller stack are checked each tick.
This adds 1,348 carried operations, for 6,798 total trial cases/operations.
Actual pool ownership/eviction, transforms, model updates, normalization,
trigonometry, weighted particle initialization, RNG and contact logic execute.
Terrain heights, projection/matrix composition, final submissions and sound are
supplied. This is instruction/state evidence, not rendered pixels or ordinary play.

Main private regressions retain all existing evidence: 284 water-construction
records; 352 ripple drawing / 617 state records (55,990 updates); 332 pool drawing /
325 state records (38,917 updates); 316 blood drawing / 548 state records (50,824
updates and 303 sounds); and all 1,200 mixed construction records / 2,270 calls /
7,475 descriptors. The main blood and mixed-construction replays use actual
disc-map terrain queries. These remain main-image instruction records, not trial
captures or ordinary-play validation.

Trial reaches 206 exact C functions / 78,400 text bytes / 145 C units, plus the
unchanged 366 read-only bytes, separate 108-byte assembly body and two color
drafts. Its 209 reviewed entries remain a partial census. All 146 trial source
units occupy 81000000..81013770 in the independent arena. Global exact C is 777
image-local functions / 397,140 text bytes / 581 units. Main coverage and its
37 drafts are unchanged; full SDK/data, other-image and ordinary-play work remains.


All thirteen image comparisons pass. Main geometry/motion/pad/file/allocator/
system/volume, particle/sprite/quad/paper/fragment/ambient/story/death/weather
checks pass, together with the private records above. Every trial suite passes
with all 146 independent units: engine, actors, I/O, models, audio, graphics,
effects, screen/resources, particles, sprites, weather, surfaces, AI, routes,
perception, combat, actor-update and input. All 34 tool tests and 214-file Python
lint/format checks pass.


## Trial quads, fragments, hit sparks and ambient emitters

This increment reuses unchanged sources already reviewed in this repository at
`0cf96d0` (Codex), with their original T1/local-research provenance retained above.
It imports no new sibling code or generated decompiler output. Trial bindings
come from the hash-checked retail TRIAL.EXE, not unverified T1 debug names.
Normalized shared candidates were checked against actual trial calls/globals,
then the pinned compiler/linker reproduced every owned byte:

| Shared main source | Trial text range | Bytes / functions |
| --- | --- | --- |
| `src/game.exe/hit_sparks.c` | `80032b48..80032c34` | 236 / 1 |
| `src/game.exe/quad_effect.c` | `80037428..80037478` | 80 / 1 |
| `src/game.exe/quad_draw.c` | `80037478..800376a0` | 552 / 1 |
| `src/game.exe/fragment_effect.c` | `80038374..80038488` | 276 / 2 |
| `src/game.exe/fragment_draw.c` | `80038b40..80038f20` | 992 / 1 |
| `src/game.exe/ambient_effects.c` | `80039604..80039834` | 560 / 2 |

The draw routine's local identity matrix owns 32 read-only bytes at
`8001283c..8001285c`. Its original prologue explicitly loads that address.
The initializer uses a separate original identity matrix at `80079544`; both
contain the expected fixed-point identity. Original DrawEffects handler-table
slots 11/12 point to DrawFragmentEffect `80038420` and DrawQuadEffect `80037478`.
Actual fragment calls establish PushMatrix `80062370`, PopMatrix `80062414`,
OuterProduct12 `800633f0`, VectorNormal `80062160`, RotMatrixX `80062e90`,
MulMatrix `800624c0` and RotTransPers4 `800628b0`. Push/pop read the stack offset
at `8007e280` and save matrix words immediately after it. These SDK/data bindings
do not count as source recovery for the SDK bodies or their original data.

`nonmatching/game.exe/fragment_init.c` also describes the complete trial
`80038488..80038b40` constructor. Compiling it at the trial address produces the
correct 1,720-byte extent but the same 30 differing words as the main draft,
primarily initial constant placement and register allocation. It remains outside
exact coverage, with no padding, register pins or source duplication. Independent
execution checks its entire construction behavior, actual allocation and SDK
matrix stack, 16 RNG calls per fragment, six UV samples all overwriting u0,
retained bytes, centroid recentering, direction normalization/cross products,
face progression and original zero-face division stop at `80038aa8`.

The eleven original jr-ra/nop bodies within `800376a0..800376c8`,
`8003835c..80038374` and `800395ec..80039604` remain unnamed and unowned.
Adjacency to the shared effect bodies does not prove their main-game identities.

The existing quad, fragment, ambient and spark expectations accept image bindings
and separately linked source, retaining the original main defaults and cases.
`tools/check_trial_scene_effects.py` passes 1,435 owned cases/operations for original,
rebuilt and independently linked trial source, including the shared initializer
draft: 42 fragment constructor/exhaustion/trap cases, 240 fragment draw cases,
62 direct lifetime ticks, three quad allocations, 576 quad draws, 320 ambient
ripple cases, 36 ambient impacts, 63 spark construction/alias cases and 93 carried
operations. Carried checks create 64 fragments and two quad records, execute 90
actual DrawEffects ticks and compare 2,647 fragment packets / 48 supplied quad
submissions. Both systems remove naturally, with empty follow-up frames checked.
All owned fields/guards, pool/free-list state, heap coalescing, RNG, handler order,
flame UV updates, returning ABI and 512-byte scratchpad guards agree. Real
allocator, transforms, SDK stack/normalization/cross products/rotation/multiply
and fragment packet helpers execute. Terrain, camera composition, projection
and final quad/sprite submission are supplied; the quad mutation callback is an
owned fixture boundary. This is not trial capture, GPU-pixel or ordinary-play
validation.

Main regressions retain 240 saved paper states / 28,038 dispatcher calls and the
complete paper replay's 655 constructors. All 1,800 saved sprite construction
records / 9,233 calls / 24,879 descriptors pass. Main quad/wind, fragments, ambient,
effect geometry, grapple launch/control, arrows and story face/flame checks pass.
These are main-image instruction records, not trial play recordings.

Trial reaches 214 matching C functions / 81,096 text bytes / 151 C units, plus
398 read-only bytes, one separate 108-byte assembly body and three complete C
drafts. The 218 reviewed entries remain a partial census. All 152 independent
units occupy `81000000..81014230`. Global exact C is 785 image-local functions /
399,836 text bytes / 587 units; the main's 477 C functions and 37 drafts are
unchanged. Forty-five prior shared trial candidates remain outside ownership.


The carried trial sprite sequence now also creates both hit-spark variants:
eleven spawns / 112 real dispatcher ticks / 963 supplied sprite submissions pass,
including the original empty-smoke retention and expiry behavior. The full sprite
suite reaches 2,654 cases with the complete independent source set.


All thirteen exact-image comparisons and 34 tool tests pass, with 215 Python
files passing lint/format checks. The affected main regressions and every trial
suite pass with all 152 independent units: engine, actors, I/O, models, audio,
graphics, effects, screen/resources, particles, sprites, weather, surfaces,
scene effects, AI, routes, perception, combat, actor-update and input. Source/SDK/
data ownership and ordinary-play validation remain unfinished.


## Trial explosions, line/projected geometry and story/screen sprites

This increment reuses unchanged main sources at `57cabdf` (Codex), retaining
their existing T1 and local-research provenance above. No new sibling source or
generated decompiler output is imported. Normalized candidates were checked
against actual hash-verified trial calls/globals and rebuilt with the pinned
compiler. The following six units add nine exact functions / 2,664 text bytes:

| Shared main source | Trial text range | Bytes / functions |
| --- | --- | --- |
| `src/game.exe/explosion_spawn.c` | `80032c34..800330f8` | 1,220 / 1 |
| `src/game.exe/line_trail.c` | `8003336c..80033554` | 488 / 3 |
| `src/game.exe/projected_quad.c` | `80033554..80033664` | 272 / 2 |
| `src/game.exe/screen_overlay.c` | `800367d4..8003680c` | 56 / 1 |
| `src/game.exe/story_sprite.c` | `80039484..800395ec` | 360 / 1 |
| `src/game.exe/world_line.c` | `80039834..80039940` | 268 / 1 |

Original handler-table slots 3/8 name DrawLineTrail `800333a8` and
DrawProjectedQuadEffect `80033598`. All SDK, pool, sprite-template and camera
bindings used here were already independently established; no SDK code/data
ownership is inferred from those bindings. The two empty 8-byte bodies at
`800330f8..80033108` remain unowned and unnamed without caller/data identity.

`check_effect_geometry.py` and the story/screen portion of `check_model_draw.py`
now accept image bindings and independently linked C. The original main cases
remain available unchanged. Shared scalar expectations cover line buffering and
color clamping, four-point projection and signed depth accumulation, shadow
geometry, world-line coordinate narrowing/aliasing, screen/depth culling, all
four packed color bytes, temporary story depth-limit expansion and signed scale
restoration. Live depth-limit and sprite mutations remain in the cases.

`tools/check_trial_geometry.py` passes 1,397 original/rebuilt/independent cases /
operations: six constructors, 28 line samples, 72 line draws, 24 projected quads,
648 actor/foot shadows, 327 world lines, 162 story/screen sprites and 130 carried
operations. The latter create both effects, append 60 points, finish the trail,
explicitly remove the persistent quad and execute 66 real DrawEffects ticks.
They compare 1,725 line / 65 quad submissions, all owned state/guards, actual
handler order, pool/free-slot lists, flame UV updates, ABI and scratchpad guards.
The capped 47-point history, continuing writes to slot 47 and final draw before
trail removal are retained. The projected quad has no invented lifetime.

Explosion expectations reuse `check_sprite_spawns.py` with trial bindings.
Another 348 construction/exhaustion/alias cases include both RNG lengths
(96 for kind 0, 30 otherwise), all signed kinds, selective full-pool eviction,
source overlap with allocated records/RNG state and kind 2 sound suppression.
The existing carried trial sprite test now includes kinds 0, 1 and 2 alongside
its other effects: fourteen construction calls / 112 dispatcher ticks / 2,021
sprite submissions. The full trial sprite suite passes 3,005 cases with all 158
independent source units. Allocation, sprite dispatch/motion, transforms,
trigonometry and normalization execute; camera composition, projection and final
line/quad/sprite drawing plus sound playback remain supplied. These checks are
not trial captures, rendered pixels or ordinary-play validation.

Main model drawing, geometry/world lines and grapple-control regressions pass.
The main sprite replay retains all 1,800 construction records / 9,233 calls /
24,879 descriptors, alongside its owned explosion, fuse and other emitters.
These saved records establish main-image instruction behavior only.

Trial reaches 223 matching C functions / 83,760 text bytes / 157 C units, with
unchanged 398 read-only bytes, a separate 108-byte assembly body and three
complete drafts. Its 227 reviewed entries remain a partial census. The 158
independent units occupy `81000000..81014cc0`. Global exact C is 794 image-local
functions / 402,500 text bytes / 593 units; main coverage is unchanged.
Thirty-nine prior shared trial candidates remain outside ownership.


All thirteen exact-image comparisons and 34 tool tests pass; all 216 Python files
pass lint/format checks. The affected main regressions and every trial suite pass
with all 158 independent units: engine, actors, I/O, models, audio, graphics,
effects, screen/resources, particles, sprites, weather, surfaces, scene effects,
geometry, AI, routes, perception, combat, actor-update and input. Full source/SDK/
data recovery, remaining images and ordinary-play validation are unfinished.


## Trial inventory, notifications, item ownership, motion and drawing

This increment reuses unchanged main sources at `47e5a9c` (Codex), retaining
their recorded T1/local-research provenance. No new sibling code or generated
decompiler output is imported. Normalized candidates were checked against the
hash-verified trial instructions, actual calls/globals and the pinned compiler.
The twelve units add nineteen exact C bodies / 4,684 text bytes:

| Shared main source | Trial text range | Bytes / functions |
| --- | --- | --- |
| `src/game.exe/item_selection.c` | `80039c14..80039f3c` | 808 / 3 |
| `src/game.exe/item_refresh.c` | `80039f3c..80039f94` | 88 / 1 |
| `src/game.exe/item_consume.c` | `80039f94..8003a020` | 140 / 1 |
| `src/game.exe/item_refund.c` | `8003a020..8003a058` | 56 / 1 |
| `src/game.exe/item_notify.c` | `8003a058..8003a254` | 508 / 2 |
| `src/game.exe/item_image.c` | `8003a254..8003a374` | 288 / 1 |
| `src/game.exe/item_pool.c` | `8003b1e4..8003b36c` | 392 / 4 |
| `src/game.exe/item_held.c` | `8003b374..8003b3a4` | 48 / 2 |
| `src/game.exe/item_motion.c` | `8003d824..8003db50` | 812 / 1 |
| `src/game.exe/item_scaled_motion.c` | `8003db50..8003df18` | 968 / 1 |
| `src/game.exe/item_draw.c` | `8003df18..8003e038` | 288 / 1 |
| `src/game.exe/item_draw_yxz.c` | `8003e038..8003e158` | 288 / 1 |

DrawItem at 8003df18 calls UpdateModelPartZYX at 800185b4; DrawItemYXZ at
8003e038 calls UpdateModelPart at 80018584. These previously verified coordinate
helpers use RotMatrixZYX 80062c00 and RotMatrixYXZ 80062970, disambiguating the
two otherwise identical drawing shapes. Inventory uses PlayerActor 80083e58,
ItemSelectionRow 80083e20 and ItemIcons 800ba138; notifications are at 800ba718.
The item pool uses storage/cursor/reset at 80084290/80084294/8008429c,
list/free-slots at 800b9fb8/800ba058 and six marker pointers at 80079564.
HeldItemModel is 80083e1c, ItemModels is 800ba660 and ItemImage is 800b9f78.
These are verified bindings, not additional initialized-data/BSS ownership.
The empty 8-byte body at 8003b36c..8003b374 remains unowned/unnamed.

The main selection, pool, motion, image and HUD fixtures now accept image
bindings/independent source, and consumption/refund expectations share the
existing pure state oracle. All supplied callback hooks observe the independently
relocated entries too. `check_trial_items.py` passes 8,882 owned cases/operations:
56 counts, 2,304 searches, 1,607 selections, 359 refreshes, 3,072 consume/refunds,
160 pickup requests, 168 notification draws, eighteen TIM palettes, 76 held-model
operations, ninety pool cases, 412 motion cases, 28 draws per rotation order and
504 carried operations across eighty steps. The carried sequence checks twelve
pickup requests and 136 sprite submissions, ending with all notices expired.

The checks retain return ABI, full owned records/guards, callback ordering,
live callback mutations, inventory byte/short narrowing, output/model aliases,
item 0 nonconsumption, notification overflow and head-only expiry, pool recycling
and original null-read traps. Actual pool/collision code, TIM parsing and SDK
rotations execute. Terrain/ray replies, water effects, sound and final model/
sprite submissions remain supplied; there is no claim of full trial item
resource/dispatcher recovery, rendered pixels, captures or ordinary play.

Trial reaches 242 exact C functions / 88,444 text bytes / 169 C units, with
unchanged 398 read-only bytes, one separate 108-byte assembly body and three
drafts. Its 246 reviewed references remain a partial census. All 170 independent
units occupy `81000000..81015f40`. Global exact C is 813 image-local functions /
407,184 text bytes / 605 units; main coverage is unchanged. Twenty-seven prior
shared trial candidates remain outside ownership.


All thirteen exact-image comparisons and 34 tool tests pass; all 217 Python
files pass lint/format checks. Main selection/pool/motion regressions and all
affected item/weapon/lifecycle fixtures pass. Existing saved JP records retain
5,080 consumption / 20,320 initiation entries and 4,260 guarded HUD updates
(4,040 notification draws / 730 pickup requests). These remain main-image
instruction records, not new trial capture/play evidence.
Every trial suite passes with all 170 independent units: engine, actors, I/O,
models, audio, graphics, effects, screen/resources, particles, sprites, weather,
surfaces, scene effects, geometry, items, AI, routes, perception, combat,
actor-update and input. Full source/SDK/data recovery, remaining images and
ordinary-play validation remain unfinished.


## Trial aiming, blade/grapple launches, ropes and grapple-controller draft

This increment reuses unchanged main sources at `b14f702` (Codex), retaining
their existing T1/local-research provenance. Five units add nine exact functions /
3,924 text bytes after checking normalized instructions, actual trial calls/
globals and a byte-exact build with the pinned compiler:

| Shared main source | Trial text range | Bytes / functions |
| --- | --- | --- |
| `src/game.exe/item_aim_trace.c` | `8003a7fc..8003abc8` | 972 / 1 |
| `src/game.exe/shuriken_launch.c` | `8003b3a4..8003b5a8` | 516 / 1 |
| `src/game.exe/kunai_launch.c` | `8003bb9c..8003bda4` | 520 / 1 |
| `src/game.exe/grapple_launch.c` | `8003c23c..8003c648` | 1,036 / 4 |
| `src/game.exe/grapple_rope.c` | `8003cb4c..8003cebc` | 880 / 2 |

The complete `nonmatching/game.exe/grapple_control.c` draft is reused separately
at trial 8003c648..8003cb4c (1,284 bytes). Comparing the original main body at
80054810 proves identical instructions after call/global relocation. Read-only
analysis uses `../tenchu-decomp/tools/shared_symbols.py` and its ELF reader at
`78c1d9725eb5`. GP references were reconstructed from the actual retail GP-relative
instructions/named main globals, because the draft schedules one GrappleTicks
load at a different offset. Every non-relocation bit remains identical. Existing
trial bindings agree, and the newly inferred GrapplePullDirection is 800ba708.
Both main and trial drafts compile to 1,284 bytes with the same 22 differing word
offsets. No duplicate C body or exact-coverage credit is introduced.

Original trial UpdateItems at 8003abc8 loads the callback table at 8007959c;
slot 6 holds ControlGrapple 8003c648, matching the launcher's handler index.
This establishes the callback identity, without claiming data or dispatcher
source ownership. GrapplePointCount/GrappleTicks/ActiveGrapple are at
80083e14/80083e18/80083e0c, ItemAimTicks at 80084298, GrapplePosition at 800ba0d8,
ItemAimPosition at 800ba650 and GrapplePoints at 800ba450. The trace result is
800b9f98. SDK normalization, square-root and cross-product entries remain the
previously verified trial bindings.

The shared aiming, blade and grapple fixtures now accept image bindings and
independently linked code. Real-cell aiming reuses the existing terrain builder
with target-specific context/default-probe addresses. Item/effect fixtures use
the selected SDK square-root address. Existing region merging accounts for the
trial's adjacent pool/global guards rather than overlapping inconsistent state.
`check_trial_projectiles.py` passes 1,302 cases/steps: 177 supplied aim cases,
120 real-terrain traces, 170 grapple launches (eleven SDK traps), fifteen helper
sequences, 98 blade launches (six SDK traps), 33 carried blade launches, 327
controller cases (one SDK trap), 147 rope/trail cases and 215 grapple lifetime
steps. The latter cover six sequences, three starting from actual launch.

All cases compare return ABI, complete owned state/guards, callback order,
mutations/aliases and retained GTE controls. The thirty-slot item recycling keeps
33 weapon trails after the carried blade launches. Negative trace counts,
node skips/cache invalidation, signed/short arithmetic, normalization/division
traps, sequential grapple yaw arithmetic, the rope blue-channel quirk and writes
beyond the capped trail history are preserved. Real pool/collision, terrain,
normalization/cross products, trigonometry, square-root and clamp code executes.
World attachments, projection, final drawing, impact particles and sound are
supplied. No trial ordinary-play, capture or pixel validation is claimed.

Trial reaches 251 exact C functions / 92,368 text bytes / 174 C units, plus
unchanged 398 read-only bytes, one separate 108-byte assembly body and four
drafts. Its 256 reviewed references remain a partial census. All 175 independent
exact units occupy `81000000..81016eb0`; the grapple draft is at `810f0000`.
Global exact C is 822 image-local functions / 411,108 text bytes / 610 units.
Main coverage is unchanged; twenty-two prior shared trial candidates remain
outside ownership.


All thirteen exact-image comparisons and 34 tool tests pass, with 218 Python
files passing lint/format checks. All affected main item/weapon/terrain fixtures
pass, including the complete grapple-targeting draft and terrain-triggered
projectile sequences. Existing private main records retain 785 shuriken / 815
kunai traces, 1,000 caltrop construction/update records, both height-query archives
and 17,250 sequential terrain probes. These remain main-image instruction
records, not new trial ordinary-play evidence.
Every trial suite passes with all 175 independent units: engine, actors, I/O,
models, audio, graphics, effects, screen/resources, particles, sprites, weather,
surfaces, scene effects, geometry, items, projectiles/grapples, AI, routes,
perception, combat, actor-update and input. Full source/SDK/data recovery,
remaining images and ordinary-play validation remain unfinished.


## Trial item resources, dispatch and teardown (2026-11-17)

The reviewed GAME.EXE item_init.c/item_update.c and their owned resource/update
fixtures at `14eefda` supply the algorithms and scalar expectations. The local
T1 ELF reader at ../tenchu-decomp/tools/reloc_c_literals.py, revision
78c1d9725eb5, was consulted read-only while inspecting compiler sections/symbols.
T1's trial ITEM.C initializer was inspected, but its different resource system
was not copied. The actual T2 trial instructions, calls, file paths and consumers
establish every changed binding. No sibling repository was modified.

| Function | Trial span | Status |
| --- | --- | --- |
| InitMissionItems | 8003a374..8003a7dc, 1,128 bytes | Complete C draft; fourteen stack-offset differences |
| FreeMissionItems | 8003a7dc..8003a7fc, 32 bytes | Exact shared reset-only body |
| UpdateItems | 8003abc8..8003b1e4, 1,564 bytes | Exact trial variant |

The loader uses archive entries 77/75/74/76 for icons 1/7/8/9, loads the shared
blade/grapple/rice models and miisyo/maki1/maki2/maki3, and clears four special-item
carrier pointers. Actual pickup stores at 8003ea38..8003eab8, HUD comparisons at
80039ad0..80039bd0 and the drop loop at 8003e36c..8003e3ec establish the
Actor *TrialItemCarriers[4] interpretation at 800ba6e0 and the item-ID table
(1,7,8,9) at 80079594. These consumer bodies/table bytes are not owned by this
increment. ColoredRiceModels is separately based at 800ba6f0. Trial omits the
campaign map-image/exploration/reveal setup. Retail retains an extra unused
256-byte stack reservation; the readable draft has no compiler-only padding.

The dispatcher preserves main held-model/aim behavior but omits campaign
unlock placement and exploration marking. Its relocated calls confirm Square0
800633c0 and TraceGrappleAim 8003ecb0; the latter is a supplied boundary here,
not claimed as recovered source. Its ItemAim global is 800ba0e8.

Another 456 item resource/dispatch cases and carried operations check eighteen
TIM palettes, twelve full resource lifetimes, 181 dispatcher/aiming cases,
eighteen held-model lifetimes and 227 actual-dispatch grapple steps. Real archive
relocation/upload preparation, heap/model construction, pool reset, SDK rotations,
normalization/squaring and overlay setup execute. The loader replaces four trial
icons, loads sixteen models and clears the four special-item carrier pointers.
It retains reads from the freed texture bundle and the second free; teardown
resets links/handlers without releasing allocations. The complete 1,128-byte
initializer draft differs only in fourteen stack-frame instructions: retail
reserves an additional unused 256 bytes. It remains outside exact coverage.
The exact dispatcher omits campaign unlock placement and map exploration while
retaining live list/callback mutations and aiming arithmetic. Six carried grapple
sequences use the real handler table through removal and twelve empty ticks.
Files, GPU uploads/sync, world points, aim replies and final drawing are supplied
boundaries; these are instruction/state checks, not ordinary-play evidence.

The main resource/update expectations were parameterized rather than replaced.
Actual trial resource parsing, allocator, model creation, templates/reset and
SDK math execute against owned synthetic inputs. The entire 177-unit independent
exact source set occupies 81000000..810174f0, with the initializer/controller
drafts separately linked at 810f0000 in their own machines. Aliasing, live callback
mutations, retained freed archive bytes, the second free, teardown retention,
list links/free-slot order, complete owned state and returning ABI are checked.
No disc assets, captured RAM or generated output are committed.


All thirteen exact-image comparisons and 34 tool tests pass; all 219 Python files
pass lint/format checks. Main resource initialization/teardown, item update/held
models, story-resource lifetimes and complete grapple regressions pass. Every
trial suite passes with the complete 177-unit independent source set: engine,
actors, I/O, models, audio, graphics, effects, screen/resources, particles, sprites,
weather, surfaces, scene effects, geometry, inventory/items, projectiles/grapples,
item resources/update, AI, routes, perception, combat, actor-update and input.
Full source/SDK/data recovery, remaining images and ordinary-play validation
remain unfinished.


## Trial pickup construction, carriers and controllers (2026-11-17)

The source and scalar expectations derive from this repository at `5c65cd1`:
src/game.exe/item_pickups.c, item_pickup_control.c, item_noop.c,
tools/check_item_pool.py and check_pickup_control.py. The shared drop, flight and
falling code now resides in src/shared/item_drop.inc, item_thrown_pickup.inc and
item_falling_pickup.inc and remains byte-identical in the main image. All trial
changes come from the user's verified TRIAL.EXE and trial/datamng.bin; no sibling
repository or copyrighted input/output is modified or committed.

| Function | Trial address | Exact bytes |
| --- | --- | ---: |
| PlaceItemPickup | 8003e158 | 532 |
| DropActorTrialItems | 8003e36c | 128 |
| DropHeldActorItem | 8003e3ec | 536 |
| ControlThrownPickup | 8003e604 | 276 |
| ControlItemPickup | 8003e718 | 1204 |
| ControlFallingPickup | 8003ebcc | 228 |
| ControlNoopItem | 8003b36c | 8 |

Actual ItemHandlers 8007959c entries 24/25/26/28 establish the four controller
identities, including the previously unnamed empty body. PlaceItemPickup's
switch records item 1/7/8/9 origins in TrialItemSpawnPositions 800ba0f8; it compares
the full int argument, separately from narrowed slot/flag storage. Refining the
common declaration from short to int preserves all main code/callers exactly.
The four-short TrialCarrierItemKinds table at 80079594 and the previously verified
TrialItemCarriers 800ba6e0 govern ordered dropping/clearing. Those arrays remain
external data spans, without recovery credit for their bytes.

The trial controller retains the main ordinary-item and grenade paths but omits
the campaign save-stock ceiling. It restricts item 1 to PlayerActor, records the
four special carriers instead of inventory/selection changes, and restores their
recorded XYZ at current Y > 5000 only after a successful height query. It retains
the previously stored floor/handler, clears the coordinate flag and leaves VECTOR
padding untouched. The original declaration/ordering and live global rereads are
preserved; source ownership and matching are established by all-byte rebuilds.

Another 1,164 pickup cases/operations cover construction/recycling, flight/
collection/settling, special-item origins/carriers and actor drops. Five carried
sequences run placement, collection, dropping, landing and recollection through
the real dispatcher; three further ticks exercise the persistent empty handler.
Trial stores carriers for item IDs 1/7/8/9 instead of changing their inventories;
item 1 is player-only. Those items return to their recorded placement origin
when a successful terrain query finds their current Y above 5000, retaining the
already-written floor/handler and VECTOR padding. Placement compares the full
32-bit item argument before narrowing the stored item/flags. Live callbacks and
carrier/table mutations, unsigned inventory wrapping, collision ownership,
notifications, reset/recycling and returning ABI are checked. The complete
180-unit executable set and 38-unit AI module execute independently together.
Actual pool, collision iteration, RNG, movement helpers, refresh/notifications and
module alert publication run. Terrain, posed world points, flight-motion results,
drawing, actor action/selection, sound and explosions remain supplied boundaries.
These are owned instruction/state fixtures, not ordinary-play evidence.

check_trial_pickups.py runs both original and rebuilt images with their original
AI overlay, then repeats against all 218 independently linked executable/module
units. The existing bounded source arena now supports an explicit aligned start
for a second pack: 81000000..81018060 for the executable, then
81018060..8101d5f0 for the overlay. Module alert publication executes the recovered
SetActorAlertPosition 800ce10c and its actual duration/notice data. Construction,
exhaustion/recycling, payload/guard preservation, full-width/short aliases, origin
updates after callbacks, item eligibility, inventory wrapping, owner restrictions,
notification order, carrier/drop mutations and returning ABI are checked with
owned synthetic state. Five carried pickup/carry/drop/settle/recollect sequences
plus the empty callback span 103 dispatch/construction operations. Flight outcomes,
terrain replies, posed world points, drawing, actions/selection, sound and explosion
remain explicit supplied boundaries. No ordinary-play, GPU-pixel or capture claim
is made.


All thirteen exact-image comparisons and 34 tool tests pass; all 220 Python files
pass lint/format checks. The main pool/constructor, pickup/refresh, resource, item
dispatch, blade launch and grapple regressions pass. Every trial suite passes
with all 180 executable units or its complete module source set: engine, actors,
I/O, models, audio, graphics, effects, screen/resources, particles, sprites,
weather, surfaces, scene effects, geometry, inventory/items, projectiles/grapples,
resources/update, AI, routes, perception, combat, actor-update and input. The new
pickup suite additionally runs all 218 executable/module units together. Full
source/SDK/data recovery, remaining images and ordinary-play validation remain
unfinished.


## Exact main/trial grapple targeting (2026-11-24)

The implementation starts from this repository's reviewed main draft and
check_grapple_aim_trace.py at `2d858b5`. Its original private JP analysis provenance
is recorded in the earlier grapple-targeting section. Direct review of the user's
verified GAME.EXE/TRIAL.EXE and their exact UpdateItems callers establishes both
identities, the shared algorithm and the single non-relocation difference.
UpdateItems calls the routine at 80052e4c in main and 8003b008 in trial.
No new sibling source or T1 body is imported.

| Function | Image | Address | Exact text bytes |
| --- | --- | --- | ---: |
| TraceGrappleAim | GAME.EXE | 8005bed0 | 940 |
| TraceGrappleAim | TRIAL.EXE | 8003ecb0 | 940 |

src/shared/grapple_aim_trace.inc is included by separate src/game.exe and
src/trial.exe wrappers. The final material rejection instruction at offset +2dc
uses 0xf00 in main and 0x300 in trial; the earlier missing-height retry still
uses 0xf00 in both. The trial scratch VECTOR is 800b9fa8. The shared source keeps
the observed trace-step backedge and material-history assignment after position
advancement. The unchanged compiler/assembler profile now matches both complete
bodies, replacing the old 944-byte main draft without compiler scaffolding.

The existing owned terrain/normalization fixture is parameterized for image
symbols, GP, final material mask and independently linked source. It checks each
image against 477 scalar-oracle supplied-height cases and 640 real-cell cases,
including all sixteen material classes, retry classification, transition/slope
rules, strict height bounds, aliases/mutations, count narrowing and SDK traps.
The extended item-dispatch fixture executes both actual traces and height queries
for 960 carried ticks per image. Two-node ledges establish an exact accepted
anchor and rejected attachment-height/behind-actor cases; camera transitions and
item selection verify reticle feedback, preserved state and aim tick behavior.
Full owned bytes/guards, query order, callbacks, square-root inputs and returning
ABI are compared. Main independently links both traces, UpdateItems and height;
trial uses all 181 executable source units. Posed world attachments and final
sprite submission remain supplied. No ordinary-play or rendered-pixel claim is
made, and no assets, captured state or generated output enter version control.

Both 2,077-case/operation targeting sets pass. The complete trial projectile
checker totals 3,379, with its grapple controller still a separate nonmatching
draft. Main item-aim and update/held regressions pass, as do trial resources/update
(456), pickups (1,164 with all 219 executable/module units) and engine (1,905).
All thirteen exact-image comparisons, 34 tool tests and 220-file Python lint/
format checks pass. Main has 478 exact C bodies and 36 drafts; trial has 261 exact
C bodies; global exact C is 833 image-local bodies / 417,496 text bytes / 617 units.
Full SDK/data ownership, remaining images and ordinary-play validation are open.


## Exact shared grapple controller (2026-11-24)

src/game.exe/grapple_control.c promotes this repository's reviewed
nonmatching/game.exe/grapple_control.c at `f452380`; original JP analysis
provenance is recorded in the earlier grapple travel section. Verified retail
bodies, exact launch/dispatch callers and item-handler entry 6 establish
ControlGrapple at main 80054810 and trial 8003c648. Both complete bodies are
1,284 bytes and differ only in relocated calls/globals. No new T1 code is imported.

The scalar flight branch now reads GrappleTicks once into the ordinary integer
counter used by the alternative rope-smoothing branch. The cached value is the
weight for all three velocity components before normalization and the later
countdown decrement. This produces the retail temporary allocation/scheduling
in both previously differing regions. Compiler flags, types, state transitions,
arithmetic and callback order stay unchanged. The same source is registered for
both image spans; the previous draft file and fixture-only draft redirect are
removed. Exact ownership follows the full byte comparisons, not behavior tests.

The existing main instruction fixture passes 327 controller cases (one SDK trap),
147 rope cases and 215 launch/anchor/pull/remove steps. The trial projectile suite
passes 3,379 cases/operations using all 182 independently linked executable units.
Its item resource/update suite passes 456 operations, including 227 carried grapple
dispatch steps; pickups pass 1,164 with all 220 executable/module units together.
Full owned state/guards, event order, normalization inputs and returning ABI are
checked against retail, rebuilt and independent C. World attachments, projection,
final drawing, impact particles and sound remain supplied. No ordinary-play or
rendered-pixel claim is made, and no assets/captures/generated outputs are committed.

All thirteen images remain exact; 34 tool tests and 220-file Python lint/format
checks pass. Main has 479 exact C bodies and 35 drafts; trial has 262 exact C bodies
and four drafts. Global exact C is 835 image-local bodies / 420,064 text bytes /
619 units. SDK/data recovery, remaining images and ordinary-play validation remain
unfinished.


## Trial blade controllers and dispatch (2026-11-24)

This increment reuses nonmatching/game.exe/shuriken_control.c,
nonmatching/game.exe/kunai_control.c and tools/check_blade_control.py from this
repository at `a1c8745`. The original private JP analysis and record provenance
remain the shuriken/kunai section above: PC revision
`e365f77e930781c51f749a3562a01f98195d7203`. The current read-only PC checkout is
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`; its existing
private/tenchu2-campaign-20261108/jp-projectile-oracle.jsonl is the replay input.
Read-only reference src/main.exe/ITEM.C and EFFECT.C in ../tenchu-decomp at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` were consulted for the trail/vector
layout. T1 uses a different projectile afterimage system; no T1 body or inferred
extra vector is imported. No sibling repository is modified.

| Trial identity | Address | Retail text bytes | Evidence |
| --- | --- | ---: | --- |
| ControlShuriken | 8003b5a8 | 1,524 | ItemHandlers[0], matching main field/instruction flow and relocated calls/data |
| ControlKunai | 8003bda4 | 1,176 | ItemHandlers[1], matching main field/instruction flow and relocated calls/data |

The verified retail ItemHandlers table is at 8007959c. All non-relocation
instructions agree with main; the direct word comparisons differ in 45 shuriken
and 41 kunai words, each accounted for by calls, global addresses or internal
jumps. Both reused drafts compile to the original text lengths under trial GP
80083a44. As in main, the eight-byte SP+0x60..0x67 interval remains unexplained:
shuriken frames are 160 retail / 152 compiled bytes, kunai 128 / 120. Only stack
offsets differ. The decompiler's left-vector array extent is not independent
evidence for an unused object. Both bodies remain outside exact source ownership.

tools/check_trial_blades.py verifies image identities and handler entries, links
all 182 executable and 38 AI-module exact units independently, and places the
two drafts in separate fixture reservations. It passes 462 scalar-oracle cases
(one SDK normalization trap), twelve carried steps and fourteen actual dispatcher
ticks across retail, rebuilt and independent source. It checks full owned state,
guards, ABI and callback mutation timing, including speed/gravity, projection
cutoff, trail ring/stop semantics, owner/contact ordering, signed midpoint wrap,
continued collision iteration after removal, and shuriken pickup handoff versus
kunai retirement. Collision iteration, trail updates, pool removal and the module
SetActorAlertPosition at 800ce10c execute. Owned-case motion/projection results,
final drawing, impact and sound are supplied. The carried sequence ends at the
shuriken handoff and does not claim its later collection.

Both main and trial also pass all 785 shuriken / 815 kunai existing JP CPU
records with actual scaled motion and terrain queries. The locally restored
VOLUME.DAT is verified against the user's existing disc import and stays in the
ignored build directory; its SHA-256 is
e7101bc7aedf9369981626fcd4c08c709a66350329da9cea55ced3002e45c770.
Complete guarded state, record outputs, callback order and unchanged terrain
resources agree. These are reused main-game instruction records, not trial or
ordinary-play captures, and projection/final graphics/effects/audio stay supplied.
No assets, captures, records or generated output enter version control.

Main blade, caltrop (167 cases/steps), mine (209), poison-dart (408) and teleport
(668) regressions pass. All thirteen images remain exact; 34 tool tests and
221-file Python lint/format checks pass. Exact C remains 835 image-local bodies /
420,064 text bytes / 619 units; trial has 269 reviewed boundaries with six drafts.
The full census, remaining source/SDK/data recovery and ordinary play remain open.


## Trial caltrop scattering and lifetime (2026-11-24)

This increment reuses src/game.exe/caltrop_control.c,
nonmatching/game.exe/caltrop_spawn.c and tools/check_caltrops.py from this
repository at `283d787`. The original JP analysis seeds and scalar/reference
review remain documented in the caltrop section above: private
jp-controllers/c/80055084.c, jp-items/800553d0.c, caltrop-oracle.py and
crates/tenchu-core/src/tenchu2/items/caltrop.rs in ../tenchu-shinobi-gaisen-pc at
`e365f77e930781c51f749a3562a01f98195d7203`. Replay reuses that sibling's existing
private/tenchu2-campaign-20261108/jp-caltrop-oracle.jsonl; its current read-only
checkout is `c3bbf1f12635002f6675aaee298b5d48813cbf2e`. No new T1 body, private
record, captured state, generated output or game asset is imported into Git.

| Trial identity | Address | Retail text bytes | Source status |
| --- | --- | ---: | --- |
| SpawnActorCaltrops | 8003cebc | 844 | Complete shared main draft emits 836 bytes; speed-store forwarding unresolved |
| ControlCaltrops | 8003d208 | 344 | Shared exact main C, no compiler-profile change |

The user's hash-verified main/trial images establish both complete bodies.
Fifteen scatter and fourteen controller word differences are accounted for by
relocated calls, global addresses and internal jumps; fixed instructions and
field offsets agree. Trial actor call sites 80025834/800296a8 select scattering;
the retail ItemHandlers table at 8007959c selects the controller at index 2.
CameraReferenceView is 80089d80, IdentityMatrix 80079544, ActorCollisions
800b88b0, rand 80071d80 and its seed 800cbe38. The standalone normal-profile
controller comparison matches all 344 bytes, and the complete target rebuild
owns that span. Scattering keeps the existing documented store/reload boundary
and owns no retail text.

The shared fixture now accepts target bindings, GP and independent source packs;
its expected collision query accepts an explicit model part for multi-item
dispatch. tools/check_trial_caltrops.py verifies image hashes and handler 2, links
all 183 exact executable and 38 module units, and places the scatter draft in a
separate reservation. It compares 67 scatter cases (two normalization traps),
87 controllers and thirteen carried steps with the scalar oracle. Six further
sequences run twelve four-item scatters and 51 actual UpdateItems ticks through
flight, landing, persistent settled drawing, contact/missing-floor retirement,
empty dispatch and four-slot reuse. All owned state/guards, RNG, callback order,
normalization fault state and returning ABI agree across retail, rebuilt and
independent source. Pool/collision ownership, iteration, RNG and SDK math execute;
owned motion/attachment outcomes, final drawing, water effects and sound are
supplied. These are 230 cases/operations, not an ordinary-play trace.

All 1,000 existing main JP caltrop instruction records pass both main and trial
four-item launch/RNG and update/cue replay using actual terrain and motion.
Terrain comes from the verified ignored VOLUME.DAT described in the trial blade
section above; complete guarded state, callback order and unchanged terrain are
also compared. No new trial capture or ordinary-play evidence is claimed.

Main caltrop, pickup/refresh (422 cases) and blade (474 cases/steps) regressions
pass. Trial pickups (1,164), blades (488) and projectiles/grapples (3,379) pass with
the complete expanded source packs. All thirteen image comparisons, 34 tool
tests and 222-file Python lint/format checks pass. Trial now has 263 exact C
bodies / 99,444 text bytes / 182 C units, plus one separate assembly body and
seven drafts in its 271-entry partial census. Global exact C is 836 image-local
bodies / 420,408 text bytes / 620 units. Full source/SDK/data recovery, complete
inventories and ordinary-play validation remain unfinished.


## Trial colored-rice reservations and collection (2026-11-24)

This increment reuses src/game.exe/item_colored_rice.c and
tools/check_colored_rice.py from this repository at `7864d8a`. Original analysis
provenance remains the colored-rice section above: private
jp-controllers/c/80055528.c, jp-items/8005577c.c, marker-oracle.py and
crates/tenchu-core/src/tenchu2/items/marker.rs in ../tenchu-shinobi-gaisen-pc at
`e365f77e930781c51f749a3562a01f98195d7203`. The existing replay input is
private/tenchu2-campaign-20261108/jp-marker-oracle.jsonl in that read-only sibling,
whose current revision is `c3bbf1f12635002f6675aaee298b5d48813cbf2e`. No new T1
code or names are imported; function identities remain descriptive and verified
against T2 instructions/callers/data, not debug symbols.

| Trial identity | Address | Exact text bytes |
| --- | --- | ---: |
| PlaceActorColoredRice | 8003d360 | 596 |
| ControlColoredRice | 8003d5b4 | 624 |

Hash-verified complete retail bodies match the shared C under the unchanged trial
compiler profile. Direct main/trial comparisons differ in sixteen placement and
31 controller words, all relocated calls, globals or internal jumps. Trial calls
placement at 800294d4; ItemHandlers[8] at 800795bc points to control. The six-entry
marker storage is 80079564, ItemModels 800ba660 and ColoredRiceModels 800ba6f0.
The trial color table is distinct from the model array's later entries, unlike
the main-image alias. Full image comparisons establish exact source ownership
for the contiguous 1,220-byte span.

The shared fixture resolves image symbols/GP, uses merged guarded target regions
and accepts complete independent source packs. Its terrain observer is separated
from the main-only mine fixture; expected placement/control and legacy main and
poisoned-rice users remain supported. The controller oracle accepts a slot so
multiple real list entries execute through UpdateItems. The new trial checker
links all 184 executable and 38 AI-module exact units independently. It passes
291 placement cases, 555 controls, twelve carried steps, and twenty further
placement/dispatch/reset operations: 878 in total.

The carried sequence fills all five colors, checks the failed sixth allocation,
releases a blocked owner's color without collection, places a replacement and
then collects the older item. The older item's release clears the replacement's
reservation. Subsequent water removal continues drawing and leaves five stale
reservations, preventing placement until reset. Ten placement attempts, eight
actual dispatcher ticks and two resets check these quirks with full owned state,
guards, callbacks and returning ABI. Actual ownership, collision iteration,
notification queue, selection refresh and SDK movement/trigonometry execute.
Owned terrain/attachment outcomes, final drawing, actor action/selection and
audio stay supplied. No rendered-marker or ordinary-play claim is made.

All 1,200 existing JP marker instruction records pass through both main and trial
placement and valid-marker updates with actual terrain. The verified ignored
VOLUME.DAT described above provides resources, whose bytes remain unchanged;
record outputs, full guarded state and callback order agree. Records/assets and
generated analysis remain outside version control. Main colored-rice (858) and
poisoned-rice (866, including two SDK traps) cases/steps pass, alongside trial
caltrops (230), pickups (1,164), blades (488) and projectiles/grapples (3,379).
All thirteen images are exact; 34 tool tests and 223-file Python checks pass.
Trial now has 265 exact C bodies / 100,664 text bytes / 183 C units, and 273
reviewed bodies including one assembly and seven drafts. Global exact C is 838
image-local bodies / 421,628 text bytes / 621 units. Full SDK/data/source recovery,
complete inventories and ordinary-play validation remain open.


## Trial arrow construction, variants and embedding (2026-11-24)

This increment reuses src/game.exe/arrow_launch.c, arrow_variants.c,
arrow_control.c, arrow_embedded.c and tools/check_arrows.py from this repository
at `43aade1`. The constructor now lives in src/shared/arrow_launch.inc with main
and trial wrappers selecting the verified fire-arrow difference. Original
analysis provenance remains the ordinary-arrow and projectile-variant sections:
private jp-controllers/c/8005c304.c, 8005c658.c, 8005ca54.c, the item exports,
ranged-oracle.py and crates/tenchu-core/src/tenchu2/items/arrow.rs in the PC sibling
at `63c82b53e5b250de947b6e508a29a3a32eecbe29`. No new T1 code/names are imported;
the earlier read-only T1 src/main.exe/ITEM.C comparison remains documented above.
The wrappers' earlier PC arrow context used `63a49603febffd9fe612a92c665e41f587393258`;
their primary evidence is the retail T2 calls/flag stores, not a PC implementation.
Names remain descriptive T2 identities, not debug symbols.

| Trial identity | Address | Exact text bytes |
| --- | --- | ---: |
| SpawnPoisonArrow | 8003f05c | 68 |
| SpawnNonWeaponArrow | 8003f0a0 | 68 |
| SpawnArrow | 8003f0e4 | 808 |
| ControlArrow | 8003f40c | 1,020 |
| ControlEmbeddedArrow | 8003f808 | 88 |

All five complete bodies match the hash-verified original under the unchanged
trial compiler profile. Main SpawnArrow remains exact at 852 bytes. Trial omits
both fire-sentinel comparisons while retaining negative-distance compensation,
RNG, basis arithmetic and ordinary item/handler/collision flags. The main still
reads the sentinel separately before registration and after collision creation.
The trial variants/controller/embedded bodies differ from main in four, 31 and
two words respectively, all relocated calls/globals/internal jumps. Actor/trap
calls at 80029f60/8004405c, wrapper calls at 8003f064/8003f0a8 and retail handler
slots 16/17 verify the relationships. The variant wrappers' own callers remain
unresolved: no direct calls or stored pointers were found in the trial executable
or three trial overlays. Their complete behavior is checked independently.

Trial TransposeMatrix at 80062930 is identical to main 80070450 across 64 bytes.
GsMulCoord2 at 80065340 corresponds to main 80072f90 across 752 bytes, with only
two relocated internal calls at offsets 0x1c/0x28, targeting offsets 0x80/0x1e0.
The bounded GTE rotation observer follows the relocated helper span. These SDK
bindings do not add source coverage. Different seeded stale stack translations
are deliberately left in place; the controller overwrites the composed
translation before it can escape into owned item state.

tools/check_arrows.py now accepts image bindings/GP and independently relocated
source packs through the generic flight/caltrop machinery. The separate scalar
oracle preserves mutable inputs, signed overflow/clamp order, contact priority,
cached-bone attachment, postincrement age and final draw after removal. The new
tools/check_trial_arrows.py links all 188 exact executable units and 38 module
units independently, verifies retail handler entries and runs 1,259 owned
cases/operations: 42 launches, 111 controls, nine embedded callbacks, 532
lifetime/recycling steps, sixty flag variants, three further carried launches
and 502 actual dispatcher ticks. Eight SDK normalization traps retain matching
fault state/callback history. Actual ownership, collision iteration, RNG, SDK
normalization/transpose/composition and bounded GTE arithmetic execute. Owned
motion replies and final drawing/impact/audio remain supplied.

The existing private/tenchu2-campaign-20261108/jp-ranged-oracle.jsonl in
../tenchu-shinobi-gaisen-pc (read-only current revision
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`) supplies 1,013 Arrow records. All pass
through main and trial with actual terrain/motion and the verified ignored
VOLUME.DAT described in the trial blade section. No record uses the fire sentinel;
owned edge cases check that difference. Recorded disable keeps the collision
index; replay separately executes the actual helper and compares complete
original/rebuilt/independent state/events. Terrain bytes remain unchanged.
These reused main-game CPU records are not trial captures or ordinary-play proof.

Main arrow checks pass 754 cases/steps plus the records. The dependent main spear
fixture passes 326 cases/steps, all 300 records and 120 terrain lifetime steps;
its nine documented capture-boundary cue differences remain visible. Required
check-all passes all thirteen images; test passes 34 tool tests and 224-file
Python lint/format checks. No generated output, game data, records or RAM are
committed. Trial now has 270 exact C bodies / 102,716 text bytes / 187 C units,
plus one assembly and seven drafts in a 278-entry partial census. Global exact
C is 843 image-local bodies / 423,680 text bytes / 625 units. Full source/SDK/data
recovery, remaining inventories and ordinary-play validation remain open.


## Trial spear traps, status clouds and gun projectiles (2026-11-24)

This increment reuses src/game.exe/spear_variant.c, spear_trap.c, status_cloud.c,
gun_launch.c and gun_control.c, plus tools/check_spear_traps.py,
check_status_cloud.py, check_guns.py and check_terrain_effect.py from this
repository at `6296d33`. All five complete source units compile unchanged for
trial. The original main recovery provenance remains the spear, cloud, gun and
projectile-wrapper sections above: private jp-controllers/c/8005caf0.c,
8005cd40.c, 8005ce94.c, 8005cf1c.c, 8005d070.c, 8005d1d4.c and 8005d480.c;
trap-oracle.py, cloud-oracle.py, ranged-oracle.py and objects-oracle.py; and
crates/tenchu-core/src/tenchu2/items/{trap,cloud,gun}.rs in the PC sibling at
`63c82b53e5b250de947b6e508a29a3a32eecbe29`. The retained poison wrappers are
established by retail instructions, not asserted private exports or known use.
Earlier read-only T1 src/main.exe/ITEM.C comparisons at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` remain documented above. No new T1
body/debug identity is imported; names are descriptive T2 identities.

| Trial identity | Address | Exact text bytes |
| --- | --- | ---: |
| SpawnPoisonSpearTrap | 8003f860 | 68 |
| SpawnSpearTrap | 8003f8a4 | 592 |
| ControlSpearTrap | 8003faf4 | 340 |
| SpawnSmokeTrap | 8003fc48 | 68 |
| SpawnPoisonCloud | 8003fc8c | 68 |
| SpawnSpitProjectile | 8003fcd0 | 340 |
| ControlStatusCloud | 8003fe24 | 356 |
| FireActorGun | 8003ff88 | 684 |
| ControlGun | 80040234 | 364 |

The five units occupy 2,880 contiguous bytes and match the hash-verified trial
image under its unchanged compiler profile. Retail main/trial comparisons have
two, 23, seventeen, thirteen and eleven differing words per unit respectively;
each is a relocated call, global reference or internal jump. Trial spear calls
are at 8003f868/80044134, smoke at 800441d4, spit at 80028ab8/8003fc50/8003fc94,
and gun fire at 8002a04c. Handler slots 18/20/22 point to the three controllers.
The gun controller's alert call resolves to the trial AI module's 800ce10c body.
Aligned JAL/address scans of trial and all three overlays find no references to
the poison-spear or poison-cloud wrappers. Their ordinary callers remain open;
the exact flag stores and downstream controller behavior establish the names.

The three existing instruction fixtures now use image bindings/GP and support
complete independently linked source packs. Spears and guns share the generic
arrow/flight foundation, while clouds use the mapped item/collision fixture.
Gun distance/terrain observers and scalar alert state follow trial addresses,
including the relocated AI module. The main terrain-trigger oracle supplies its
main symbol set and fire-sentinel policy to shared arrow/cloud launch methods.
This keeps its existing real-projectile checks compatible with the shared oracles.

tools/check_trial_traps.py independently links 193 exact executable units and
38 module units, verifies the three retail handler entries, and checks 2,019
cases/operations with eighteen matching SDK traps. The spear suite contributes
842 cases/operations, including twelve launches and 504 actual UpdateItems ticks;
clouds contribute 801, including six launches and 166 dispatcher ticks; guns
contribute 376, including sixteen launches and eighty dispatcher ticks.
Spear sequences retain ignored motion returns, age-35 reversal, age-40 expiry,
drawing after removal and subsequent collision checks. Two three-cloud cycles
retain emission types, age-dependent growth, final extents, simultaneous removal
and reuse. Eight gun combinations each execute two complete shots, preserving
delayed resolution, contact/miss distinctions and actual AI-module alert writes.
Empty ticks verify that removed items no longer dispatch. Signed age/coordinate
edges, live callbacks, aliases, full guarded state and returning ABI are checked.

Actual pool/collision ownership, contact iteration, SDK normalization/distance
and AI alert publication execute. Owned flight/trace replies, world attachments
and final drawing/impact/smoke/audio remain supplied boundaries. The existing
private/tenchu2-campaign-20261108 records in ../tenchu-shinobi-gaisen-pc, current
read-only revision `c3bbf1f12635002f6675aaee298b5d48813cbf2e`, supplement them:
jp-trap-oracle.jsonl provides 300 cases and 120 further terrain lifetime steps;
jp-cloud-oracle.jsonl provides 24 lifetimes / 1,944 updates; jp-ranged-oracle.jsonl
provides 544 gun records. All pass main and trial. Spear replay checks both the
recorded disabled-index boundary and actual helper, retaining nine explicitly
explained cue differences. Gun replay executes actual targeted/free terrain
traversal and height queries. The verified ignored VOLUME.DAT described above
supplies unchanged resources. These are reused main CPU records, not trial play
captures or ordinary-play proof.

The dependent main terrain-trigger suite passes 638 owned cases, thirty real
projectile/retrigger sequences and all 5,000 existing jp-objects-oracle.jsonl
surface records. Trial arrows pass 1,259 cases/operations and 1,013 records with
all 231 units independently linked. Required check-all passes all thirteen
images; test passes 34 tool tests and 225-file Python lint/format checks. No game
data, records, RAM or generated outputs are committed. Trial reaches 279 exact
C bodies / 105,596 text bytes / 192 C units and 287 reviewed boundaries including
one assembly and seven drafts. Global exact C is 852 image-local bodies /
426,560 text bytes / 630 C units. Full source/SDK/data recovery, complete
inventories and ordinary-play validation remain open.


## Trial shared camera engines (2026-11-24)

This increment reuses src/game.exe/camera_terrain.c, camera_smoothing.c,
camera_clip.c, camera_stealth.c and camera_init.c, and the corresponding five
tools/check_camera_*.py instruction fixtures from this repository at `6b9f64a`.
All source bodies compile unchanged. The original camera-recovery sections above
record their main-image provenance: ../tenchu-decomp/src/main.exe/CAMERA.C,
game_types.h and main.exe.h at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`, plus
../tenchu-shinobi-gaisen-pc/crates/tenchu-core/src/tenchu2/camera.rs,
camera/{geometry.rs,follow.rs}, crates/tenchu-assets/src/tenchu2/camera.rs and
crates/tenchu-pc/src/tenchu2/tests/source_camera.rs at
`63c82b53e5b250de947b6e508a29a3a32eecbe29`. T1 CAMERA.C and the PC geometry source
were consulted read-only again at the current revisions
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` and
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`. No T1 debug identity or different
PC camera policy is substituted for the hash-verified T2 trial instructions.

| Trial identity | Address | Exact text bytes |
| --- | --- | ---: |
| GetActorTerrainPitch | 80040668 | 304 |
| PushCameraFromWalls | 80040798 | 1,164 |
| SmoothCameraVector | 80040ea4 | 512 |
| MakeCameraDifference | 800410a4 | 676 |
| ClipCameraRay | 80041864 | 1,320 |
| SelectStealthCamera | 80042700 | 480 |
| InitCamera | 80043664 | 180 |

The complete five units have 37, 41, 27, 22 and eleven changed retail words versus
their main counterparts; every change is a relocated global, call or internal
jump. Trial GP-relative camera accesses resolve through 80083a44. CameraMode,
CameraSnap and CameraActor are 800842b0/800842b8/800842bc; the current character
is the signed short at 80083e4e. CameraLookSmoothing/CameraEyeSmoothing resolve to
8007a0f4/8007a104; StealthCameraPoses is 80079c24. The latter structures/table stay
original data. The exact local push initializer is separately owned at 80012a98
(file offset 0x1298), with its full 64 bytes verified by the complete image build.

Aligned JAL/address scans of TRIAL.EXE and its three overlays find pitch called
at 800413a8, wall push at 80041e78/80042374, camera difference at 80041f30,
clipping at 80041df8/8004279c/80042828, and selection at 80042b00/80042edc.
Smoothing has nine call sites within MakeCameraDifference. Initialization is
called at 80049bd8/8004a128/8004a58c/8004a738/8004a9f0/8004aa9c/8004aaf0/
8004ae8c/8004b080. No aligned stored entry pointers or overlay references were
found by that scan; this does not close the indirect-call census. The raw endpoint,
placement and dispatcher entries are bound for calls without claiming their
source ownership. Trial's 3,460-byte dispatcher differs from the 3,916-byte main
body and needs its own variant review.

The generalized camera fixtures preserve owned scalar expectations, guarded
memory, live mutation points, division traps and returning ABI while accepting
target symbols/GP and arbitrary independently linked source packs. They observe
resolved source entries and target math/RNG/terrain addresses. The original
bounded GTE model remains unchanged; it is not a complete GPU/GTE implementation.
check_trial_camera.py verifies both image identities and links the full 198-unit
trial executable source set. It passes 3,151 owned cases/operations: 339 terrain,
934 smoothing (including three division traps), 790 clipping, 832 stealth and
112 initialization cases, plus 144 carried smoothing ticks. The carried sequence
feeds both view differences back into retained vectors over nine mode/action/
snap phases, retaining speed and direction history. Actual geometry/SDK math,
RNG and color restoration run. Terrain/placement replies and the initialization
update callback remain supplied; the color helper remains a separately reviewed
nonmatching source boundary even though its original instructions execute here.

Optional --main-private/--volume regression links all five shared main units
together. The private/tenchu2-campaign-20261108/jp-camera-oracle.jsonl and
jp-camera-view-oracle.jsonl files in the PC sibling at current read-only revision
`c3bbf1f12635002f6675aaee298b5d48813cbf2e` contain 5,520 camera and 2,000 SDK view
records. The earlier camera sections document camera-oracle.py and
camera-view-oracle.py provenance. All records pass, using the verified ignored
VOLUME.DAT described above and actual MCD terrain/SDK math. Pitch/push/smooth/
difference/clip/selection execute 343/4,214/1,756/1,601/2,369/139 times. Saved state,
full guards, callback order, ABI and map immutability agree. World roots,
underwater presentation and final view submission keep the recorder boundaries;
SDK view records separately check matrices. These are existing main-game CPU
records, not new trial captures, rendered evidence or ordinary-play proof.

All five main owned suites pass. Required check-all passes all thirteen images;
test passes 34 tool tests and 226-file Python lint/format checks. No assets, RAM,
records or generated outputs are committed. Trial reaches 286 exact C bodies /
110,232 text bytes / 197 C units, with 462 read-only bytes and 294 reviewed
boundaries including one assembly body and seven drafts. Global exact C is
859 image-local bodies / 431,196 text bytes / 635 units. Trial's other camera
bodies, complete inventories, SDK/data recovery and ordinary-play validation
remain open.


## Trial camera endpoints and complete dispatcher candidate (2026-11-24)

This increment reuses nonmatching/game.exe/camera_endpoints.c,
camera_placement.c, camera_first_person.c and camera_update.c, plus the owned
camera/GTE and replay machinery from this repository at `1782d77`. The dispatcher
is now shared through src/shared/camera_update.inc and separate main/trial
wrappers. The main compiled candidate retains exactly its previous 21 differing
words. Trial-specific behavior comes from the user's hash-verified TRIAL.EXE,
including its complete caller/control-flow and data-address evidence.

The prior main camera sections above record the PC camera sources, private
jp-controllers C exports and recorder provenance. T1
../tenchu-decomp/src/main.exe/CAMERA.C::{MakeCameraPosition,CameraType1,
CameraDirection} at `78c1d9725eb5bd7da87b974ab87a3395f36619d8` was consulted
read-only again. Its different demo frame annotations and camera workspaces do
not explain the T2 sixteen-byte gaps and are not treated as T2 debug evidence.
The PC camera geometry source at read-only revision
`c3bbf1f12635002f6675aaee298b5d48813cbf2e` supplies context already documented
above; no safe-indexing, snapshot or optional camera policy is substituted for
trial's observed reads and branches.

| Trial identity | Original text | Remaining candidate differences |
| --- | ---: | --- |
| TransformCameraEndpoints, 80041348 | 1,308 bytes | 33 stack instructions |
| SolveCameraPlacement, 80041d8c | 748 bytes | Eight frame/save instructions |
| MakeFirstPersonCameraDifference, 80042124 | 1,500 bytes | 71 stack instructions |
| UpdateCamera, 800428e0 | 3,460 bytes | Fourteen frame/save and seven reflection-register instructions |

All four candidates reproduce their original text lengths. Each frame is sixteen
bytes shorter; no dummy variables, padding or register pins are added to repair
it. Complete main/trial endpoint/placement/first-person comparisons have 45/27/46
relocated words respectively, and trial C reproduces every non-stack word.

Trial endpoint callers are 80041da8/8004278c/80042818, placement callers are
800428b0/80042e98/80042f8c/80042fb8/80042ff4/80043540, first-person is called at
80042a24, and UpdateCamera at 80043700/80049d08. Aligned scans find no stored
entry pointer or calls in the three trial modules; the full indirect audit remains
open. Transform setup uses SDK SetRotMatrix/SetTransMatrix at 800627a0/800627d0.
The origin table is 80079fa4; eye histories are 800ba728/800ba738/800ba748.
Held action is the signed short at 80083e24, aim pitch/yaw are 800842b4/800842b6,
and orbit/hold/last-mode/death-style/held-yaw are 800842a0/a4/a8/ac/ae. These are
verified actual operands, not inferred by applying one main-to-trial offset.
CameraPoses/CameraIdleModes/CameraReadyModes are 80079610/80079b90/80079ba4.
The 1,408 pose bytes, 896 stealth-pose bytes, 336 origin bytes and 32 smoothing
bytes match their main counterparts exactly and remain original data.

Trial reverse mode branches directly to view application at 8004354c; six local
words at entry SP minus 0x70 are read without initialization. Freeze mode's entry
path clears actor target +92, sets snap and temporary mode 15, calls unpreferred
stealth selection, copies the view and restores mode 22. Death mode chooses a
fixed pose by the unsigned actor-kind range 0x10..0x11 instead of campaign roll/
zoom/orbit. Other controller policy is shared. Two local SVECTOR literals compile
exactly to sixteen bytes at 80083e28, but remain unowned with the nonmatching body.
The common main pose workspace stays in the shared implementation; no new
artificial storage is introduced for the trial frame.

The target-aware replay retains identical initial stack bytes and subsequent
writes across records, including vector padding. check_trial_camera_drafts.py
has 368 owned cases: 72 actor-kind/death cases, 288 freeze/entry/snap/target/action/
material cases and eight reverse cases using two explicit stack seeds. Original,
rebuilt and independently linked exact helpers agree. The new dispatcher C
passes the 360 initialized cases; the strict reverse comparison fails with
changed view coordinates, exposing the unresolved frame extent rather than
hiding it. Supplied placement/selection outputs and terrain/color/view boundaries
isolate this policy; these owned cases are not complete camera or play evidence.

All 5,520 main-camera inputs in private/tenchu2-campaign-20261108/
jp-camera-oracle.jsonl, from the PC sibling at current read-only revision
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`, execute through trial with actual
terrain/SDK math and all 198 exact executable units independently linked.
The adapter explicitly disables main recorded-output expectations for trial and
compares full original/rebuilt/independent trial state instead. Counts are
343 pitch, 4,284 push, 1,756 smooth, 1,536 difference, 2,956 clip, 274 selections,
3,230 endpoints, 1,810 placements, 2,782 first-person and 5,520 updates. The endpoint
and first-person drafts also pass together. Full guards, ordered callbacks,
returning ABI and map immutability agree. The verified ignored VOLUME.DAT described
above supplies the MCD resources. World roots, underwater presentation and final
view submission retain recorder boundaries. These are reused main CPU inputs,
not trial captures, rendered output or ordinary-play proof.

All 5,520 original main camera outputs and 2,000 SDK view matrices also pass after
the replay generalization. Trial's partial reviewed census increases to 298:
286 exact C, one assembly body and eleven complete drafts. Exact global coverage
stays 859 image-local C bodies / 431,196 text bytes / 635 units. No new text,
initialized data or SDK implementation is claimed as exact source ownership.

The reviewed camera/math span 80040668..80043718 is contiguous: fifteen entries,
12,464 original text bytes, no gaps or overlaps. Eleven exact C bodies own 5,448
bytes; the four complete drafts account for the remaining 7,016. This is a local
subsystem boundary audit, not completion of the trial executable or its data/SDK.

The strict --draft placement --draft update --separate-drafts run exits with
failure after all 5,520 records. Its ignored .build/trial-camera-draft-mismatches.json
identifies 2,205 placement failures and 148 dispatcher failures in disjoint rows.
All changed memory is the fourth VECTOR word at 800b878c; corresponding ray
payloads differ, while camera fields and callback/entry counts agree. The original
and rebuilt/independent exact-helper machines have no failures. Placement's first
difference is record 11; the dispatcher's is record zero. Sixty-five saved inputs
reach reverse mode but retain equal difference words; separately seeded owned
cases reveal the frame's coordinate effect. Unwritten state is neither zeroed nor
masked. The diagnostic remains a failing command and adds no exact coverage.

Required check-all passes all thirteen image comparisons; test passes 34 tool
tests and 227-file Python lint/format checks. The standalone owned policy checker
also passes without private records; its reported candidate coverage explicitly
excludes reverse-stack equivalence. Assets, RAM, generated outputs and private
records remain ignored and uncommitted.

The reverse mismatch is also reproducible without private input records:
`./dev.sh python3 tools/check_trial_camera_drafts.py --draft update` runs the
owned policy cases against the draft and fails on the first seeded reverse case.
The default command passes the original/independent-helper reverse cases and
only claims the draft's initialized death/freeze subset; it does not silently
turn that reverse comparison into a pass.

## Trial map helpers and mission-loading graphics (2026-11-24)

This increment reuses this repository's verified main implementations from
`d23aa55`: src/game.exe/{map_object_find_action,map_object_collision_remove,
map_object_screen,map_distance,mission_loading}.c. Their original main recovery
and provenance are recorded in the corresponding sections above. No algorithm or
T1 debug identity is inferred from a similar function name. Full trial bodies,
relocated operands, callers and target builds are independently checked.

| Trial function | Address / text bytes | Main counterpart | Changed retail words |
| --- | --- | --- | ---: |
| FindMapObjectAction | 80043c58 / 168 | 8005e110 | 6 |
| UnregisterMapObjectCollision | 80047b38 / 80 | 8004e0d4 | 3 |
| IsMapObjectOnScreen | 800481dc / 276 | 8004f168 | 2 |
| ShowMissionLoading | 8004c12c / 996 | 800627ac | 19 |
| GetMapVectorLength | 80051b20 / 208 | 8004b46c | 3 |

All changed words are actual call/global/internal-jump relocations; every fixed
instruction, field offset, branch, constant and register matches. Compiling the
unchanged main bodies with trial's actual GP 80083a44 reproduces all 1,728 bytes
under the pinned profile. Comments explain preserved quirks without changing the
main or trial instructions. No padding, register pins, new assembly exceptions or
compiler flags are introduced.

The action count/pointer are 800842d4/800842e0; dynamic object count/pointer are
800842d0/800842d8. Trial contact caller 80047e60 supplies kind at object +116 and
the signed object index; the result selects a 112-byte action and writes state
at +108. The lookup body reads kind/target at +104/+106 and preserves negative
count returning zero. Dynamic drawing calls removal at 8004953c after failed
screen acceptance or a negative model index. The removal wrapper compares the
full signed index only against the upper count bound, uses a 120-byte record,
and tests the collision slot at +86 against -1 before calling the independently
recovered SetModelPartCollision at 8002d95c.

Object screen callers are 8004886c and 80049514 in static/dynamic drawing.
The helper uses MapViewRotation at 800ca750 and SDK ProjectVertexGte at 80063450;
the latter's input loads and RTPS instruction identify its role. Its 68 inline
SDK matrix/screen transport bytes have the same accounting as the main C body;
external projection SDK code remains original coverage. The separate length
copy is called at 80051d58 after three component gates in map visibility.
The same instruction shape also occurs at camera GetVectorLength 80040cd0;
caller context, not the duplicate signature alone, establishes the map identity.

Loading uses the original cached pointer at 80083e70, DrawingPage 80084204 and
path at 80012cd0, which still names o:\cdimage\game\image\kuji.tim. Verified trial
calls are LoadFile 80015528, GsGetTimInfo 80066180, LoadImage 8005ebc8, DrawSync
8005e91c and vfree 800149ec. Eighteen executable JAL sites include recursion at
8004c4a4: mission setup calls span 800499e0..80049bb4 and another loader's calls
span 80052c00..80052cbc. The trial/menulay.bin sites 800cc770 and 800cc848 pass
steps seven/eight. Aligned scans of all three trial modules find no further calls
to these five entries, and no aligned stored entry pointers. This is not a full
indirect-call audit. The helper's source ownership does not recover its callers
or the menu overlay.

Read-only sibling revisions were rechecked: tenchu-decomp
78c1d9725eb5bd7da87b974ab87a3395f36619d8; tenchu-shinobi-gaisen-pc
c3bbf1f12635002f6675aaee298b5d48813cbf2e; tenchu-decomp-glitch-research
05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511; tenchu-viewer
677cdc1f37710eec17b0479e7714dc3be09f2003. T1 src/main.exe/WORLD.C::IsVisible was
consulted again: its radius/near-depth test differs from the T2 point predicate
and is not imported. The PC private/tenchu2-campaign-20261108/
jp-game-module/c/800627ac.c and jp-controllers/c/8005e110.c remain analysis seeds
already documented above; their inferred types do not supersede retail frames,
field widths or callers. The research README's BizHawk workflow and viewer
README's distinction between presentation culling and collision/vision support
the existing evidence boundaries; no new gameplay policy is imported from either.

check_trial_map_helpers.py links all 203 exact executable units independently
and runs 225 lookup cases, 57 screen cases, 386 collision-removal cases and 345
vectors at each length entry. Complete owned state/guards and returning ABI agree
with original/rebuilt trial. Lookup keeps negative-count and first-duplicate
behavior. Screen checks retain all scratchpad words/padding and matrix registers,
including changed limits and signed short edges, while supplying RTPS results.
The 384 repeated-removal cases execute 768 calls; two additional live mutations
change the collider slot or global owner/count at the removal-helper boundary.
Actual collision removal checks the current slot and retains the selected part
pointer. Negative/wrapped indices, noncanonical negative sentinels, flags and
repeated removal remain visible. SDK square root executes with the established
bounded leading-zero hook, checking wrapped absolute/square/rescaling arithmetic.

The existing mission-loading fixture now takes explicit target symbols/GP and
independent source packs. Its 730 owned cases and two actual-asset lifecycles pass
trial, with 1,022 loading entries, twelve file acquisitions, 977 parses, 13,991
uploads, 974 synchronizations and 37 frees observed per build. Each lifecycle
retains the same heap/cache across steps zero through eight and repeated cleanup.
All 65,536 pixel words execute in both conversion modes. Full descriptor, local
row/padding, heap, globals, guarded inputs, ordered callbacks and returning ABI
are checked. Three missing images stop at parser argument four; widths exceeding
sixteen are an explicit unchecked stack-overwrite boundary, not fixture coverage.
Actual trial SDK TIM parsing and allocator free execute; file acquisition and
GPU upload/sync are supplied. The ignored .build/blade-replay/VOLUME.DAT provides
the same verified 4,628-byte KUJI.TIM identity recorded above. No image pixels,
original path/cache data, RAM or generated output are committed.

Main regression remains 732 loading cases, 57 screen / 574 ambient-sound cases,
and 765 contacts / 225 lookups after generalizing the shared fixtures. Required
check-all passes all thirteen image comparisons and test passes 34 tool tests
plus 228-file Python lint/format checks. These are bounded CPU and disc-asset
checks, not trial captures, visible output or ordinary-play proof.

Trial exact C increases to 291 functions / 111,960 text bytes / 202 C units;
read-only ownership stays 462 bytes and separate assembly stays 108 bytes.
Its 303-entry partial inventory contains those 291 bodies, one assembly body and
eleven drafts. Global exact C is 864 image-local functions / 432,924 text bytes /
640 C units. Main remains 479 exact C functions and 35 drafts. Full trial and
module inventories, larger object/map/editor functions, remaining main matching
gaps, SDK/data ownership and ordinary-play validation remain open.

## Trial object contacts, frame dispatch and cleanup (2026-11-24)

src/trial.exe/map_object_contacts.c reconstructs the complete retail body at
80047b88..800481dc: 1,620 exact text bytes and the 48-byte switch table at
80012b9c. src/trial.exe/map_object_dispatch.c reconstructs DrawMapObjects at
8004980c / 248 bytes and FreeMapObjects at 80049904 / sixty bytes. Both units
compile exactly under the pinned unchanged profile, including all frame/save
instructions and store order. No compiler-only storage, barriers, register pins,
assembly exception or altered optimization option is used.

The starting knowledge is this repository's main map_object_contacts.c and
map_object_dispatch.c at `aa9642f`, with their earlier provenance recorded above.
The PC private/tenchu2-campaign-20261108/jp-controllers/c/8004e124.c was consulted
read-only again at c3bbf1f12635002f6675aaee298b5d48813cbf2e. Its partial vector
inference and campaign branches do not override the trial instruction evidence.
T1 src/main.exe/WORLD.C::DrawConstruction was reviewed for prior rendering context
at 78c1d9725eb5bd7da87b974ab87a3395f36619d8; no T1 object body or debug identity is
imported. The other read-only references remain tenchu-decomp-glitch-research
05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511 and tenchu-viewer
677cdc1f37710eec17b0479e7714dc3be09f2003. Descriptive T2 names follow the verified
callers, field accesses and existing declarations, not unavailable T2 symbols.

Trial's contact handler uses a 96-byte frame and initializes two complete VECTORs
at frame +24/+40 with Y velocities -512/-128. Only the first is passed onward by
its remaining branches; both memset calls and initializations are present in
retail. The original main body is 4,164 bytes. Trial removes the map-cell gate,
rolling/paired-door/collapse behavior, material updates and item-drop RNG. Its
switch has twelve entries for kinds 4..15: 4 targets 800480ec, 5 targets 80047cc0,
6/7 target 80047db4, 11/13/15 target 80047f24, 14 targets 80047e94, and the four
other kinds return to iteration at 80047c58. There are eight handled kinds.

The weapon fragment path uses a fixed cube: copy all four translation words,
subtract 500 from X/Z/Y, and store 1,000 in the extent's X/Z/Y fields. The fourth
extent word remains untouched. Impact paths zero only those three fields.
Weapon fragments receive speed ten / gravity seven and age 45; impacts receive
speed 180 / gravity ten. No source model dimensions, terrain changes, drops or
random calls are introduced. The model pointers reside directly in a static
table at 800bcc50. include/map_object.h declares this separately as
TrialMapObjectModels[] rather than changing main's allocated MapObjectModels
pointer or inventing a verified table length. Fragment bounds are at 800bcb18.
Their BSS/data ownership remains separate from these C functions.

Door masks, first action match, negative action-count behavior, record/slot
removal, attacker-owner resampling and all global reloads follow the original.
The explosive-object exclusion at 80048120..8004813c indexes ActorCollisions by
the object index; the contact index supplies the other exclusion. This preserves
the campaign bug. Explosion handling sets collision flags to 5007 and publishes
an alert through actual trial/datamng.bin::SetActorAlertPosition at 800ce10c.

DrawMapObjects reads MapFlameContact at 800bcb38 and saves its slot to
PreviousMapFlameCollision at 80083e5c. Unlike main, every contact with body flag
2000 is burned: actor kind and drawn-weapon flag are not gates. Burn precedes sound
and the actor's current position is reloaded afterward. Flame removal follows
iteration. The dispatcher then calls static drawing at 800485b0, dynamic drawing
at 80049280, the recovered contact handler and action updates at 80043718, in that
order. The direct map-draw caller at 8004f338 passes ModelDepthLimit shifted left
four; its mission-frame caller at 80049d18 confirms the engine path. The sole
trial contact caller is inside this dispatcher at 800498d8.

Cleanup loads and frees static objects at 800842dc, dynamic objects at 800842d8
and actions at 800842e0, in order. It leaves their pointers stored and does not
free the separate model table. All three original vfree calls execute in checks.
No direct call or aligned stored entry pointer for cleanup was found in trial or
its three modules. An executable scan also found no addiu/ori materialization
with that entry's low halfword. This does not close its indirect-reachability
audit. No overlay contains a direct call/aligned pointer to the three new entries.

check_trial_map_contacts.py uses the established guarded-memory, collision, ABI
and heap models. It links all 205 exact executable units plus 38 exact AI-module
units independently, loading each original/rebuilt module at its verified base.
All source jump-table targets relocate with the independently linked contact
body. Tests check complete state/guards, both original local vectors, ordered
callbacks and returning SP/GP/saved registers against original/rebuilt execution.

The 599 owned contact cases cover handled/ignored kinds, every low six-bit door
mask, player ownership, action flags/counts/first matches, signed model/collision
slot gates, ignored cell indices, contact bits 0/31/63, narrowed distances,
wrapped coordinates and retained VECTOR words. Nine live-boundary scenarios
mutate player position/pointer, object arrays, contact owners, counts, models or
the static model table. The 129 dispatch cases additionally cover the removed
campaign actor gate, negative/absent/active flame slots, mixed body flags,
full-width distance arguments, burn-time position changes and draw-time changes
that the later contact stage must see.

Eight carried scenarios exercise all eight handled kinds over two six-frame
contact cycles each: 96 actual frame-dispatch/contact calls with empty frames,
contact onset, post-contact frames and explicit rearming of the same owned slot.
Effects occur once per cycle. Drawing and action updates remain bounded callbacks,
so this does not establish complete object animation or natural resource loading.
Ten cleanup scenarios each execute twice, checking all free permutations, aliases,
null/interior/unknown pointers, live changes to later array pointers, coalescing,
and unchanged stored array/model pointers. Sixty actual vfree calls execute.
The allocator model is reused from the existing background fixture.

Per build, the combined checks observe 824 contact entries, 2,120 queries,
184 removals, 42 action lookups, 73 AI alerts, 89 fragment requests, 22 explosion
requests, 28 burns and sixty frees. Static drawing, dynamic drawing and action
updates each run 225 times around the actual recovered contact stage. Collision
iteration/removal, lookup, AI alert publication and heap free execute. Drawing,
action updates, rumble, sound, burns, fragments and explosions remain supplied
boundaries. The checker rejects unexpected terrain, RNG or item-drop calls.
No rendered output, new trial recording or ordinary-play proof is claimed.

Required check-all passes all thirteen image comparisons; test passes 34 tool
tests and 229-file Python lint/format checks. Trial reaches 294 matching C
functions / 113,888 text bytes in 204 C units, plus 510 C read-only bytes and the
separate 108-byte assembly body. Its partial inventory has 306 reviewed entries:
294 C, one assembly, eleven drafts. Global exact C is 867 image-local functions /
434,852 text bytes in 642 C units. Main remains 479 exact C functions and 35
drafts. Trial's action controller at 80043718..80043c58, larger drawing/loading/map
routines, remaining main matches, full inventories/SDK/data and ordinary-play
validation remain open. Assets, RAM and generated analysis are uncommitted.


## Trial object action controller (2026-11-24)

src/trial.exe/map_object_actions.c recovers UpdateMapObjectActions at
80043718..80043c58: 1,344 exact text bytes, with the sixteen-entry switch table
at 80012ad8 / 64 bytes. The pinned executable profile matches all instructions,
including the 88-byte frame, without GP overrides, register pins, barriers,
compiler-only storage, assembly substitutions or optimization changes.

The starting implementation is this repository's src/game.exe/map_object_actions.c
at `a474bc1`, whose main counterpart is 8005d78c / 2,436 bytes. Its earlier
provenance remains recorded above. The read-only PC seed
private/tenchu2-campaign-20261108/jp-controllers/c/8005d78c.c was consulted at
c3bbf1f12635002f6675aaee298b5d48813cbf2e. Its partial local-vector inference is
not used in place of the trial's actual sixteen-byte memset/copy instructions.
T1's object/construction context in src/main.exe/WORLD.C remains a reference at
78c1d9725eb5bd7da87b974ab87a3395f36619d8; no T1 action body or debug identity is
imported. Other read-only references remain tenchu-decomp-glitch-research
05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511 and tenchu-viewer
677cdc1f37710eec17b0479e7714dc3be09f2003. T2 names remain descriptive.

Trial's switch spans kinds 4..19. Its destinations are 800437ec for kind 5,
80043818 for 6, 800439a4 for 7, 80043b90 for 10/11, 80043bbc for 12/13 and
80043be8 for 14/15. The other seven entries join iteration at 80043c1c.
Out-of-range kinds also skip. Campaign kinds 0/1/2/9 have no action behavior in
this body. The retained timer and collapse paths were checked against every
original instruction; sharing the main implementation was only a starting point.

Both full VECTORs at frame +24/+40 are initialized, with Y velocities -512/-128.
Only the second is passed by remaining trial actions. Its unused predecessor is
retained because the original instructions initialize it, not to manufacture a
matching frame. The fragment area is two VECTORs at 800ba758, immediately after
the camera history and before the HUD icons. The first copies all four object
translation words; its XYZ offsets are -1000/+1000/-1000. Extent XYZ are
2000/100/2000 and the fourth word is unwritten. Fragment models come directly
from TrialMapObjectModels at 800bcc50, with speed ten / gravity fifteen. This
adds only a linker binding, not ownership of initialized table/BSS bytes.

Active actions require bit 8000. Timers retain that bit as they advance and
expire above low values 60, 150 or 300; collapse kinds clear it each update.
Kind 6 fragments only at state 31, then plays sound 38 and probes terrain at
position Y-500. Kind 7 probes first, adds two to a signed node height when present,
adds twenty to object Y and plays sound 3c; at state 41 sound 38 precedes fragments.
Both read the current node again for final division/material edits, using the
low byte of the live action count OR 4400. Kind 7 also clears node height.
Terrain's return value is ignored. Callback-induced pointer/state changes and
wrapped arithmetic retain the retail read/write order; the signed target is
cached before rumble even if its action row later changes.

The sole direct trial executable call is 800498e0 inside DrawMapObjects, after
UpdateMapObjectContacts at 800498d8. No direct call or aligned stored pointer to
80043718 was found in trial/datamng.bin, trial/mapmake.bin or trial/menulay.bin.
This is not a complete indirect-call audit. The existing contact handler's 8032
state now executes collapse/deactivation in that same actual frame in the fixture.

check_trial_map_contacts.py extends the existing owned-state oracle with trial's
retained action policy. Action updates are no longer supplied. It independently
links all 206 exact executable units (205 C and one assembly) and 38 AI-module C
units, including relocated action/contact switch tables. All 599 contact cases,
129 dispatcher cases, 96 carried contact frames and ten repeated-cleanup cases
continue to pass. Unexpected terrain calls from contact handling still fail;
only the action stage can consume supplied terrain replies. RNG/item-drop calls
remain forbidden throughout.

Another 428 cases exercise all handled/ignored kinds, inactive/high-bit states,
thresholds/wrap, signed negative counts and targets, count/row indices through
257/256, null and alternate terrain nodes, ignored missing/extreme height returns,
wrapped node/position arithmetic, and fourteen callback-mutation modes. The
mutations expose cached target indices, reloaded array/action pointers, changed
phase/model/count/node, live fragment bounds and full local-vector reads. Guards
include both object/action lists, terrain nodes and globals, model pointers,
effects, collisions, actors, AI alerts, RNG and all locally initialized words.

The 1,442 additional carried steps comprise 1,224 timer updates, ten unreactivated
collapse updates, 78 explicitly reactivated collapse steps and 130 real frame
updates. A persistent kind-5 contact rearms only at frames 0, 61 and 122. Collapse
reactivation is an owned input and stops after destruction; it is not evidence
for the still-supplied drawing stage. The contact/action local-vector windows
overlap by 24 bytes during frame dispatch. Their complete 40-byte union is
checked without resetting retained stack bytes between frames or omitting pads.
The original/rebuilt/independent executions agree in complete guarded state,
ordered boundary payloads and returning SP/GP/saved registers.

Per build the combined suite observes 954 contacts, 2,095 actions, 2,510 collision
queries, 184 removals, 42 lookups, 76 AI alerts, 189 fragment requests, 22 explosions,
28 burns, 209 terrain replies and sixty frees. Static/dynamic drawing each run
355 times. Collision iteration/removal, lookup/action updates, alert publication
and heap free execute; terrain replies, drawing, rumble, sound, burn, fragment
and explosion construction remain supplied. These are CPU fixtures, not visible
output, new trial recordings or ordinary-play proof.

The unchanged main action regression passes 626 cases. Required check-all passes
all thirteen image comparisons; test passes 34 tool tests and 229-file Python
lint/format checks. Trial reaches 295 exact C functions / 115,232 text bytes in
205 C units, plus 574 read-only bytes and the separate 108-byte assembly body.
Its partial inventory has 307 reviewed entries: 295 exact C, one assembly and
eleven drafts. Global exact C reaches 868 image-local bodies / 436,196 text bytes
in 643 C units; main remains 479 exact C bodies with 35 drafts. Larger trial
object/map/loading/drawing paths, main matching gaps, full inventories/SDK/data/
indirect audits, editor modules and ordinary-play validation remain open.


## Trial object rendering, broken models and flame lifetimes (2026-11-24)

The six functions at 800482f0..8004980c now have complete reviewed C. Exact units
are src/trial.exe/map_object_flame.c (800482f0 / 704 bytes), map_object_remnant.c
(CreateMapObjectRemnant 800489b8 / 1,148 and FreeMapObjectRemnant 80048e34 / 96),
and map_object_breaking.c (80048e94 / 1,004). Their 2,952 text bytes match under
the unchanged pinned profile. Flame alone marks PreviousMapFlameCollision as a
GP external; remnant/breaking need no overrides. No frame fillers, register pins,
barriers, inline instruction replacements or optimization changes are used.

nonmatching/trial.exe/map_object_static.c and map_object_dynamic.c cover the
complete 1,032-byte / 1,420-byte bodies at 800485b0 / 80049280. Static has eight
remaining projection argument scheduling/register words; dynamic has 28 words
from the exchanged loop/model-table registers and their frame saves/restores.
Both retain the original text length and full frame extent, and both execute in
the fixture. Neither is installed in the matching manifest or counted as exact C.
Their GP externals are the respective object count and array pointer, as verified
by original instructions. MapStaticObjectCount is bound at 800842d2.

The code seeds are this repository's five corresponding main map_object_*.c
sources at `32b49e2`; main bodies, callers and earlier provenance are recorded
above. The PC private/tenchu2-campaign-20261108/jp-controllers/c/80050db8.c and
800503b0.c were consulted read-only at c3bbf1f12635002f6675aaee298b5d48813cbf2e.
T1 src/main.exe/WORLD.C::DrawConstruction was revisited for construction context
at 78c1d9725eb5bd7da87b974ab87a3395f36619d8; no T1 drawing body or debug identity
is imported. Other read-only references remain tenchu-decomp-glitch-research
05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511 and tenchu-viewer
677cdc1f37710eec17b0479e7714dc3be09f2003. Trial instructions and callers establish
the names and variants; there are no known T2 debug symbols.

The executable's direct calls are flame 800497bc, static 800498c8, remnant
80048eb8, remnant-free 80048fdc, breaking 80049588 and dynamic 800498d0. No aligned
stored pointers to those entries were found in the executable; no direct calls
or aligned pointers were found in its three overlays. This establishes the
object-frame/breaking chain but does not close the indirect-call audit.

Static drawing is reduced from main's 2,096 bytes. Negative/effect records are
skipped; actor-relative distance is always used. Signed header values >=2,000
use the full distance with no pitch or screen predicate. Other records use
signed division of wrapped distance*3 by four. Values >=700 set mode 8001;
smaller models use pitch cutoffs +/-1,500 with no campaign near exception.
The screen test remains conditional above 3,000 and narrows all arguments.
Static X rotation and phase stay untouched, yaw is copied, Z is cleared, and
there is no unconditional final mode OR. Dynamic drawing retains its 6/7 mode,
pre-culling state advance and negative-model gate, omits campaign alternate-origin,
near-pitch and map-cell logic, and registers kind 19 as well. Trial's registration
body is still supplied in this fixture and remains separate source work.

Trial kind-18 flame placement interprets the field at object +118 as a placement
variant: 10/20/70 offset Y by -2150/-900/-1150; 30 offsets Y by -500 and X/Z by
500 according to yaw 0/1024/2048/other. Other variants keep the copied coordinate
Y. All four original translation words are copied. The existing campaign `cell`
member is documented at this trial use rather than renamed without loading proof.
Flame receives scale 1024 and the variant; its body overrides scale to 4096/2048
for 20/30, copies direct XYZ and retains all 36 sprite bytes. Nonpositive projected
depth clears phase. Positive depth preserves the original signed division and
short scale clamping before sprite submission. Every kind can allocate a flame
collision; kind zero uses 150/100/150 and other kinds 500/300/500. The old slot is
restored after coordinate publication, then the current low phase byte is ORed
with the returned/stored slot. Callback-set bit 7 is preserved at that last reload.

Remnants reuse the main algorithm through trial's static model table: four heap
allocations, a cached source header with later live model reads, complete 88-byte
root/part copies, signed vertex offsets, -2000 to -1000 vertex adjustment, at most
three copied faces, UV-byte additions of seventeen and attacker yaw stored in
signature. Fewer than three selected faces leave the allocated remainder intact.
Breaking creates on state one, uses YXZ rotation for falling/tilting, draws remnant
then original model, and frees after state 80 before invalidating the object.
The campaign sound at state 30 is absent. Cleanup retains the null guard and
ordered faces/vertices/header/model frees, including aliases and null members.

check_map_object_remnant.py now accepts explicit heap/call/table/rotation bindings
for its resource cases. Main defaults retain their original addresses and
expectations; trial uses its own static table and SDK RotMatrixYXZ. The new
check_trial_map_rendering.py independently links all 209 exact executable units
(208 C and one assembly) plus the two drawing drafts. Original, rebuilt and
independent execution pass 71 resource cases, 537 static/dynamic cases and 893
flame cases. The latter include 84 genuine zero-divisor instruction traps.
Cases cover live model/list/count/kind changes, projection-result narrowing,
wrapped coordinates, signed counts, pitch/height/range edges, static retained X,
flame offsets/scales, null/negative/existing slots, alias-like callback writes and
all copied/retained VECTOR and sprite words. Unexpected sound, RNG, terrain and
fatal-error calls are rejected.

Five broken-object lifetimes carry 420 dynamic updates, twenty actual allocations
and all cleanup through coalescing. Their nonzero yaw and tilt exercise YXZ order
with actual SDK math. Three flame scenes carry 540 actual DrawMapObjects frames,
including the recovered drawing, flame helper, contact handler and action update.
The latter stages have no active work for these kind-18 objects, but their writes
over the drawing's local vector are retained and checked. Projection is invisible
for ticks 20..24; each scene allocates at 70, 117 and 164, then removes that
collision on the following frame. Nine flame allocations result. Neither the
stack nor heap is reset between carried ticks.

Per build, observed calls are 77 creations, 308 allocations, 77 copies, 3,079
coordinate updates, 147 remnant-free entries, 304 heap releases, 1,723 model
submissions, 1,155 supplied registrations, 125 actual unregistrations, 325 collision
operations, 671 screen replies, 1,473 clears/projections and 1,122 sprite submissions.
Complete owned state/guards, initialized local buffers, ordered payloads and
returning ABI agree. Trap cases compare writes/events up to the trap and make no
returning-ABI claim. Allocation/free/copying, SDK transforms, flame collision
allocation/removal and the recovered object frame stages execute. Projection,
screen replies, final model/sprite submissions and object collision registration
remain supplied. No visible output, new trial capture or ordinary-play evidence
is claimed. Assets, RAM and generated disassemblies/reports remain ignored.

Main regressions pass 71 resources, 23 paired-model cases and sixty blend cases.
Trial contacts/actions pass with all 247 exact executable/AI units. Required
check-all passes all thirteen images; test passes 34 tool tests and 230-file Python
lint/format checks. Trial reaches 299 exact C functions / 118,184 text bytes in
208 C units, with 574 read-only bytes and separate assembly 108 unchanged. Its
313 partial reviewed boundaries comprise 299 exact C, one assembly and thirteen
drafts. Global exact C is 872 image-local bodies / 439,148 text bytes in 646 units;
main remains 479 exact C with 35 drafts. Registration/loading, larger map/mission/
editor paths, remaining matches, complete SDK/data/indirect audits and ordinary
play remain open. The registration body at 800478e0 / 600 uses kind-specific fixed
dimensions but leaves dimension registers unwritten for unhandled kinds; that
boundary must be preserved rather than silently initialized in future source.


## Trial collision registration and visibility transitions (2026-11-24)

RegisterMapObjectCollision at 800478e0..80047b38 now has a complete 600-byte C
draft in nonmatching/trial.exe/map_object_collision.c. The seed was this repo's
nonmatching/game.exe/map_object_collision.c at `7e859a5`, with trial behavior
derived from the original instructions and its dynamic-draw caller at 80049560.
A whole-image scan found that one direct call and no aligned stored pointers;
the three trial overlays contain neither. This does not close indirect calls.

T1 src/main.exe/WORLD.C::DrawConstruction was consulted for context, read-only
at 78c1d9725eb5bd7da87b974ab87a3395f36619d8. No T1 registration implementation or
debug identity was imported. Other read-only references remain the PC repo at
c3bbf1f12635002f6675aaee298b5d48813cbf2e, glitch research at
05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511 and viewer at
677cdc1f37710eec17b0479e7714dc3be09f2003. No new external code or data is copied.
There are no known T2 debug symbols.

The pinned build with MapDynamicObjects as its only GP external preserves all
600 text bytes of extent and the 56-byte frame. Six instructions at
80047950..80047964 differ: retail constructs the ActorCollisions base in V1
before the slot*48 index in V0; the draft constructs the index in V1 and base in
V0, then adds them into S6. The other 144 instructions match, including saved
register allocation and the final dimension stores. The draft is excluded from
config/units.json and exact C coverage. No padding, register pins, barriers or
instruction replacement is introduced.

The entry has no object-count/index bounds test. Registration requires an exact
-1 sentinel and kind !=18, then calls the actual SetModelPartCollision. Its
signed-short result is retained as an int. The collision record is cached while
the object pointer is reloaded; flags 1000 and owner are written before dimensions.
The handled dimensions are:

- Kind 4: 1000/400/1000.
- Kind 5: yaw-rotated half-width 1000 and half-depth 10, height 500, flags 1200.
  Each of the four cos/sin calls reloads the array pointer and signed yaw. The
  selected kind and owner remain cached across those calls.
- Kinds 6/7: 1000/5/1000, flags 1200.
- Kind 14: 30/4000/30.
- Kind 15: 500/(placement+300)/500.
- Kind 11: height placement+300; yaw quadrants 0/2 use 1000/500 for X/Z,
  while quadrants 1/3 use 500/1000.
- Kind 13: 1000/(placement+300)/1000.

The placement field is the existing campaign `cell` member at object+118; its
broader trial loading meaning is not yet recovered. LHU loads, quadrant masking
and final halfword narrowing are preserved. Unhandled kinds leave width, height
and depth uninitialized; original and pinned draft store incoming S4/S3/S0 low
halves. Three incoming register patterns and actual drawing callers verify this
machine behavior. The C source explicitly records the quirk instead of adding
initialization. It does not promise portable behavior under a different compiler,
and ordinary reachability of these input kinds remains unproven.

check_trial_map_rendering.py now links the registration draft alongside both
drawing drafts and all 209 exact executable units, for 212 independent units.
Registration is no longer a supplied boundary. Its new 875 cases cover every
handled kind, signed yaw/quadrant/height edges, unhandled kinds and register
patterns, exact versus other negative sentinels, full-width index multiplication,
ignored signed object counts and collision counts -1/0/63/64. Mutation cases
replace the array during allocation, change yaw between all four trig calls,
replace array/kind during trigonometry, and turn an initially absent slot into
an existing one at the helper entry. Observed 48-byte collision payloads prove
flags/owner publication before trig callbacks. Ninety-eight carried steps check
repeated registration, one-time removal, repeated removal and reallocation.

Eleven full-frame sequences (kinds 0/4/5/6/7/11/13/14/15/18/19) run ninety frames
each, with eight visible and two hidden frames in each ten-frame group. The 990
frames perform 91 allocations and 91 removals, including flame allocation/removal
and the drawing caller's inherited dimensions on unhandled kinds. Each sequence
carries memory without resetting between calls. Actual static/dynamic drawing,
registration/removal, contact and action stages execute; contacts/actions have
empty input in these visibility scenes. This does not add collision generation
or active-contact/action-chain coverage beyond the separate existing fixture.

The prior 71 resource cases, 537 drawing cases, 893 flame cases (84 actual division
traps), five breaking lifetimes / 420 ticks / twenty allocations and three flame
lifetimes / 540 full frames / nine allocations still pass. Per build totals are
77 creations, 308 allocations, 77 copies, 3,944 coordinate updates, 147 remnant-free
entries, 304 heap releases, 2,515 model submissions, 2,878 registration entries,
365 unregistrations, 1,338 collision operations, 254 cos and 254 sin calls from
registration, 671 screen replies, 1,545 local clears/projections and 1,194 sprite
submissions. Three overflow diagnostic calls use the expected message pointer.
All owned memory/guards, ordered payloads and returning ABI agree. Division-trap
cases still stop at the actual trap without a returning-ABI claim.

SDK trigonometry, slot clearing/allocation, deferred removal, heap/model lifetimes
and recovered frame stages execute. Screen/projection replies, final model/sprite
submissions and overflow diagnostic output remain supplied; sound, RNG and terrain
remain forbidden in these scenes. This is CPU evidence, not an ordinary-play
recording or rendered validation. No assets, captured RAM or generated listings
are committed.

Required check-all passes all thirteen exact image comparisons; test passes all
34 tool tests and 230-file Python lint/format checks. The reviewed trial inventory
now has 314 entries: 299 exact C, one assembly and fourteen complete drafts.
Exact coverage remains trial 118,184 text bytes / 208 C units and global 872
image-local bodies / 439,148 text bytes / 646 C units. Main remains 479 exact C
and 35 drafts. Next are trial object/model loading and the 80043d00..800478e0
control span, with the candidate initializer at 800469f4 and its placement tables
needed to resolve the registration input domain. Remaining matches, broader map/
editor work, complete SDK/data/indirect audits and ordinary play remain open.


## Trial map object initialization and trap targets (2026-11-24)

Four trial entries were recovered from the original Japanese TRIAL.EXE under
the existing verified image identity. This repository's src/game.exe/map_object_load.c,
include/map_object.h and include/terrain.h at `99fd05d` supplied campaign record
layout context. Trial placement is a separately recovered implementation: it
walks 12-byte grid cells rather than the campaign's loaded file records.

Read-only T1 references at 78c1d9725eb5bd7da87b974ab87a3395f36619d8 were
src/trial.exe/BuildTrialCollisionMap.c and src/trial.exe/terrain_geometry.h.
They helped interpret 16-byte terrain surfaces, coverage masks and the ten-to-one
renderer/collision scale. T1's two-byte trial cells are not the T2 layout; no T1
initializer body or debug identity was imported. Other read-only reference
revisions remain PC c3bbf1f12635002f6675aaee298b5d48813cbf2e, glitch research
05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511 and viewer
677cdc1f37710eec17b0479e7714dc3be09f2003. No new code or data from those trees
was copied, and sibling repositories were not modified. T2 has no known debug
symbols; the names here describe verified behavior.

The reviewed entries and whole-image direct-call evidence are:

- FindTrialTrapTarget 800455f8..8004571c, called at 800476d4.
- TagTrialActionSurface 8004571c..80045808, called at 80046e4c, 80046f64 and
  8004785c.
- IsTrialTrapCovered 800463e0..80046524, called at 80046c18 and 800475c0.
- InitTrialMapObjects 800469f4..800478e0, called at 80050c68.

No aligned stored pointers to these entries were found in the executable, and
none of the three trial overlays contains a direct call or aligned pointer to
them. This scan does not close indirect reachability. Original disassembly and
standalone compiler listings remain ignored under .build/.

TagTrialActionSurface is exact for all 236 bytes with no GP external declarations.
FindTrialTrapTarget has the correct 292-byte extent with seven T2/T3 allocation
differences at 800455f8/8004564c/800456ac/800456c4/800456d0/800456d4/800456f0.
IsTrialTrapCovered has the correct 324-byte extent with 41 address/arithmetic
scheduling differences. The initializer emits 3,176 bytes against 3,820 and uses
a 104-byte frame against 112. It combines equivalent kind-6/7 and common
breakable initialization branches in readable scalar C. Its GP externals are
PreviousMapFlameCollision, MapDynamicObjectCount, MapStaticObjectCount,
MapObjectActionCount, MapStaticObjects, MapDynamicObjects and MapObjectActions;
MapObjectModelCount uses absolute addressing. All three drafts are excluded from
config/units.json and exact C totals. No compiler-only padding or register pins
were introduced.

Verified trial storage is TrialMapObjectModels at 800bcc50 (twelve pointers),
TrialObjectDefinitions at 800bcc80 (twelve four-byte rows) and TrialMapLayout at
800bccb0 (32-by-32 twelve-byte cells). Each cell contains terrain/rotation and
object/rotation bytes, packed heights, action and two still-unknown halfwords.
The high height byte drives object placement. TrialTrapProbeOffsets at 8007a164
contains (0,200), (200,0), (0,-200), (-200,0); TrialTrapActionOffsets at 8007a174
uses the corresponding 1000-unit offsets. These data spans remain unowned image
coverage; the fixture supplies owned values without adding binary data to git.

Target selection counts used low bits with signed-short accumulation and uses
strictly smaller wrapped Manhattan distances. It permits reuse when switches
outnumber targets or all targets were used, retains the first tie and returns
-1 when no candidate beats 32767. Surface tagging uses strict rectangle edges,
full-width height equality and first-match termination. Coverage combines the
cell's terrain orientation and height with the probe table, uses strict edges
and node.y below the computed height, and adds no new index guards.

Initialization retains four ordered allocations/clears, action-zero kind 19,
dynamic/static placement, collapse tags, flame/breakable metadata, trap assignment
and finalization/free. Trap action Y narrows to signed short before VECTOR storage.
The different count/fill action-cap rules can write beyond the counted dynamic
array; tests retain the affected heap and action bytes. Footprint changes can
also reduce filled trap entries without reducing the cached allocated count.
These are CPU-derived behaviors, not claims that ordinary maps trigger them.

The new check_trial_map_loading.py executes all 210 exact executable units and
the three drafts from independently linked source, alongside original and
rebuilt images. An owned scalar placement model computes expected records,
surface changes and callback order; its heap operations use the separately
verified original allocator component. Actual valloc/vfree/memset, selection,
coverage, tagging and FreeMapObjects execute in all three compared builds.
ApplyTrialObjectFootprint at 80045808, ShadeTrialObjectTerrain at 800467ec and
FinalizeTrialObjectSurfaces at 80046250 remain supplied callbacks, including
explicit mutation cases. RNG, file loading, drawing and diagnostic output are
forbidden during these cases.

All 3,208 helper cases and 288 layouts / 302 carried load-free lifetimes pass.
They include strict boundaries, full-width arithmetic, target reuse/ties and
retained flags, all placed kinds, rotations/heights, covered traps, zero/negative
model counts, cap disagreement and changed metadata/coverage between passes.
The signed-short loop wrapping on target counts above 32767 is outside this set.
Per-build placement entries are 3,869 selections, 3,574 tags, 1,349 coverage
queries, 1,208 allocations/clears/frees, 410 footprint calls, 281 shade calls and
302 finalizations. Full guarded owned memory, all heap bytes, ordered payloads
and returning ABI agree. Memory is carried through repeated loading and cleanup;
recorded input, instructions or rendered pixels are not substituted for source.

The rendering fixture also passes with 213 independent units, including its 990
visibility frames, 420 breaking ticks, 540 flame frames and 84 actual division
traps. Contacts/actions pass with all 248 exact executable/AI units and retain
their 96 contact frames and 1,442 carried action/frame steps.
Required check-all passes thirteen exact images; test passes 34 tool tests
and 231-file Python lint/format checks. This is CPU evidence, not new ordinary
play, GPU output or complete trial map construction. No assets, binaries, RAM
or generated compiler/disassembly outputs are committed.

Trial's partial inventory reaches 318 reviewed boundaries: 300 exact C, one
assembly body and seventeen complete drafts. Exact trial text is 118,420 bytes
in 209 C units; global exact C is 873 image-local functions / 439,384 text bytes
in 647 units. The prior 574 trial read-only bytes, separate 108 assembly bytes
and main 479 exact C / 35 drafts are unchanged. Next are actual footprint and
terrain shading/finalization, object/model loading, broader map/editor recovery,
remaining matches, SDK/data/indirect audits and ordinary-play verification.


## Trial object footprints and terrain-model shading (2026-11-24)

This increment recovers six entries directly from the verified Japanese
TRIAL.EXE and the placement calls recovered at `8717516`. T1's read-only
src/trial.exe/BuildTrialCollisionMap.c at
78c1d9725eb5bd7da87b974ab87a3395f36619d8 provides context for central 0660 masks,
raised surfaces and the collision/renderer scale. T2's neighbor-query rules,
rectangle compaction and model-shading bodies are separately recovered; no T1
body or debug identity was imported. Shared structures come from this repo's
include/terrain.h and include/model.h at `8717516`.

Other read-only references remain ../tenchu-shinobi-gaisen-pc at
c3bbf1f12635002f6675aaee298b5d48813cbf2e (docs/tenchu2-sandbox.md),
../tenchu-decomp-glitch-research at 05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511
(reference/ghidra_types.h search), and ../tenchu-viewer at
677cdc1f37710eec17b0479e7714dc3be09f2003 (PROVENANCE.md). These contain no imported
implementation for the new entries. Siblings remain unchanged. T2 has no known
debug symbols; all six names are descriptive identities checked against callers.

Exact C and direct callers:

- ApplyTrialObjectFootprint 80045808..80045ab0 / 680, called at 80047274/80047508.
- FinalizeTrialObjectSurfaces 80046250..800463e0 / 400, called at 8004789c.
- ShadeTrialObjectTerrain 800467ec..800469f4 / 520, called at 800472f8/80047550.

Complete drafts and direct callers:

- GetTrialObjectFootprint 80045ab0..80045c08 / 344, called at 80045ea0. Current
  compiler extent is 348 bytes, with no frame.
- ExtendTrialObjectFootprint 80045c08..80046250 / 1,608, called at
  80046374/800463ac. Current extent is 1,560 with a 72-byte frame versus 80.
- ShadeTrialTerrainModel 80046524..800467ec / 712, called at 800469bc. Current
  extent is 708; both versions have a 16-byte frame.

All six use absolute globals without GP external declarations. Whole-image scans
found no aligned stored pointers to them, and no direct calls or aligned pointers
in the three trial overlays. Indirect reachability remains open. Compiler and
original listings remain ignored; only the three exact bodies enter units.json.

The verified flat sixteen-pointer TrialTerrainModels table is at 800c00a0.
TrialFootprintNeighborTests at 8007a114 and TrialFootprintNeighborMasks at 8007a128
contain nine halfwords each, indexed by the eight surrounding positions in a
3-by-3 neighborhood; the center is skipped. TrialRectangularFootprints at 8007a13c
contains nineteen shape masks and a zero terminator. These spans retain raw image
ownership. The fixture supplies explicit owned mask values; it does not commit
extracted binaries, game models or generated data.

The trial grid is now declared as [32][32]. Its physical 12-byte layout is
unchanged. The initializer draft consequently emits 3,208 bytes with a 120-byte
frame versus retail 3,820/112; the coverage helper remains 324 bytes with 41
differing words. Both are rechecked through all prior loading cases. No extra
stack space, register constraints or fake instructions are added to close gaps.

Placement uses shape bits 0..3, matches strict rectangle interiors at the cell's
height and replaces division masks, retaining material bits and adding 4000.
Definition height times ten selects the raised level, with a strict <-600 early
exit. Shape 1 uses 0660; shape 2 uses 0ff0/6666; shape 4 selects four half-cell
masks by rotation. Kinds 0/3 return. Other kinds preserve the original unwritten
mask: pinned exact C stores incoming T3's low half if a raised node is found.
Thirty-three cases cover kinds 5..15 and three register seeds. This is evidence
about the pinned implementation, not portable C or ordinary reachability.

The query's negative-base rejection precedes the empty-object sentinel. Kinds
1/2 require equal short heights; kind 4 uses the earlier height rule alone.
Extension caches the original footprint while applying live node/table changes,
queries even neighbors irrelevant to its mask, and retains row-major order.
Recognized raised masks become full rectangles with narrowed 50-unit edge trims.
Finalization skips masks zero/-1, takes the first eligible overlapping surface,
orders by signed Y, then skips through that pair's second index. Equal heights,
aliased nodes and interleaved eligible surfaces are covered explicitly.

Model shading caches the face/vertex pointers but reloads the model header's
signed face count between faces. Exactly -1 is the skipped vertex offset; other
signed offsets align through arithmetic shift by three. Positive vertex Y skips
shading. Optional cardinal half-plane gates use rotation's low fifteen bits.
The two texture-page paths retain their separate distance divisors, horizontal
limits and cutoffs. Written pairs of shade bytes retain wrapping 1-distance.
The wrapper calls four terrain chunks in fixed order with signed /8 and %8,
2000-unit local coordinates, 16000-unit neighbor offsets and short rotation.

check_trial_map_terrain.py runs original, rebuilt and 219 independently linked
units (213 exact plus six drafts). Its scalar oracle computes mask neighborhoods
and rectangular bounds independently and compares all guarded inputs/outputs,
the full owned heap, callback payloads and returning ABI. All 3,313 helper cases
pass: 1,280 queries, 648 placements, 643 extensions, 38 finalizations, 479 model
shaders and 225 dispatchers. Cases include all nineteen rectangle masks, strict
edges, inherited registers, aliasing, halfword/full-width wrap, live query/table
changes, positive/negative heights, signed/unaligned vertex offsets and cutoffs.
An overlapping model header/face case verifies the changing face count.

Twelve owned layouts carry their surfaces, shaded models and heap through 36
load/free lifetimes. Actual placement, trap selection/coverage, tagging, footprint,
query, extension, finalization, shading, allocation/clearing and cleanup execute.
Only dispatcher-only out-of-grid tests supply the shading leaf. Per-build totals
are 5,933 queries, 828 footprint calls, 850 extensions, 74 finalizations, 1,667
model-shading calls, 297 dispatchers, 72 trap coverage calls, 108 tags, 36 trap
selections and 144 allocations/clears/frees. No file loading, rendering, RNG or
diagnostics execute. Initial model resources and terrain nodes are synthetic;
ordinary play and rendered output are not established.

The existing loading checker retains all 3,208 helper cases and 288 layouts / 302
lifetimes with 216 units. Required check-all passes thirteen exact images; test
passes 34 tool tests and 232-file Python lint/format checks. No assets, RAM or
generated build/disassembly output is committed. Trial reaches 303 exact C /
120,020 text bytes / 212 C units; its partial inventory has 324 reviewed entries
(303 exact C, one assembly, twenty drafts). Global exact C reaches 876 functions /
440,984 text bytes / 650 units. Next are object/model resources and the broader
map builder, remaining matches, SDK/data/indirect audits and ordinary play.

## Trial theme resources and packed-map decoding (2026-11-24)

Primary evidence is the user's Japanese TRIAL.EXE, SHA-256
`68f4ae7fcda79557719e4067f51918a2759e4976039bec6e5012d346ab957a7e`,
loaded at 80012000 with file base 80011800 and GP 80083a44. Reviewed instructions
cover 8004c66c..8004d078 and 8004f40c..8004f47c, together with the pack loader at
80015760..80015850. Trial mapmake callers were checked against
`discs/jp/modules/trial/mapmake.bin` and its pinned config/images.json hash.
Generated listings remain ignored under .build. No extracted files, model bytes,
textures, captured RAM or new ordinary-play recordings are committed.

Read-only references consulted at these unchanged revisions:

- `../tenchu-decomp` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`:
  `src/trial.exe/LoadTrialEditorTheme.c` and
  `src/trial.exe/SetupTrialObjectivePlacements.c` supply theme-lifetime and
  placement context. Their structures/implementations are not transplanted.
  T2's archives, source/rendered model separation, cell fields and placement
  strides come from its own instructions and callers; there are no T2 debug
  symbols supporting the new descriptive names.
- `../tenchu-shinobi-gaisen-pc` at
  `c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
  `docs/tenchu2-sandbox.md`: its supported campaign imports explicitly exclude
  TRIAL/editor-built stages; they do not establish these resource semantics.
- `../tenchu-decomp-glitch-research` at
  `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`,
  `reference/ghidra_types.h`: no matching TrialMap/TrialPlacement/TrialMission/
  TerrainGroup/TrialTile declaration was found. No field identity was inferred
  from that absence.
- `../tenchu-viewer` at `677cdc1f37710eec17b0479e7714dc3be09f2003`,
  `PROVENANCE.md`: viewer metadata is Gaisen-derived and is not T2 type evidence.

Within this repository, main `map_object_load.c`, `terrain_effect.c`,
`map_load.c`, `model_create.c`, `model_free.c`, `file_pack.c`, `pointer_bundle.c`
and the file/model/graphics headers were compared with trial behavior. The shared
`nonmatching/game.exe/file_pack_load.c` is reused directly: at trial address
80015760, all non-stack instructions match; eight frame/save words differ because
the source emits a 32-byte frame rather than 112. Its code length is 240 in both.
It remains a complete nonmatching draft, not exact C or raw assembly ownership.

The earlier 80043d00..80045454 resource-path estimate was incorrect. The first
1,284 bytes are a terrain-effect dispatcher and the rest is HUD code. The trial
dispatcher excludes actor kinds 10/11 from the dead-camera transition and uses
pad-angle horizontal arrows with direction.pad=1; main uses actor-relative aim.
These are boundary research notes; the dispatcher is not added to coverage here.

New exact bodies and direct-call evidence:

| Body | Address / bytes | Caller |
| --- | --- | --- |
| FreeTrialMap | 8004cbe0 / 240 | trial 8004b6c0 |
| FreeTrialMapTheme | 8004ccd0 / 192 | mapmake 800cda64 |
| FindTrialTerrainVariant | 8004cd90 / 132 | decoder 8004cee4 |
| FreeTrialTerrainModels | 8004f40c / 112 | full cleanup 8004ccb4 |

LoadTrialMapTheme at 8004c66c / 1,396 has callers at trial 80045594 and mapmake
800cc9fc; its complete draft emits 1,384 bytes with the same 56-byte frame.
DecodeTrialMap at 8004ce14 / 612 is called at 8004cb74; its complete draft emits
596 bytes with a 40-byte frame versus 48. Its input/source and placement-base
address allocation differs; source uses the explicit 164-byte placement type.
No compiler-only padding, barriers or register constraints are added. The four
exact bodies alone enter units.json. The partial inventory adds all seven bodies,
including the reused pack-loader draft. Whole-image scans of trial and its three
overlays found no aligned stored pointers to these seven entries. The pack loader
has direct executable calls at 80049a48, 8004b6dc, 8004c6c8 and 8004c9c4; no other
direct calls to these entries were found beyond those listed. This does not close
indirect reachability or the complete trial boundary census.

Verified data bindings are recorded without taking binary data ownership:

- GP+430/434 are terrain workspace/build-scratch pointers, +438/43a are layout
  object/active placement counts, +440/442 are group/source-model counts, and
  +44c is generated-chunk count. Existing MapObjectModelCount remains GP+444.
  Archive pointers are GP+8a4/+8a8 (800842e8/800842ec).
- TrialMapResourcePath is 800bcbd0. TrialPackedMap is 800bad98 (1,024 two-byte
  entries); TrialMapPlacements starts at 800bbd98, twenty rows of 164 bytes.
  Only kind/column/row are named; the remaining 161 bytes stay unresolved.
- Expanded TrialMapLayout stays at 800bccb0, 32 by 32 twelve-byte cells. Bytes
  +8/+10/+11 now name terrain variant, source-model index and placement index.
  Byte +9 is cleared by decoding but remains semantically unknown.
- TrialTerrainGroups at 800bfcb0 uses twenty-byte rows with a signed entry count
  at +2 and tile indices at +4. TrialTerrainDefinitions at 800bff80 has action
  and heights halfwords. TrialMapSettings at 800c0080 is provisionally sixteen
  halfwords; the loader only establishes defaults at offsets 6 and 22.
- TrialTerrainModels at 800c00a0 is the existing sixteen-chunk table. The separate
  source-model pointer table starts at 800c00e0. Object models/definitions remain
  at 800bcc50/800bcc80.
- Original format/directory strings beginning at 80012d10, through the object
  archive format at 80012df8, establish the numbered
  `edit\\map%02d.cab`, stage list/definition files and terrain/object texture/model
  archives. Owned fixture strings reproduce these short operational paths.

Loading narrows the theme and retention flag to signed shorts. It copies group
and definition records with two-byte alignment, loads/relocates texture bundles
inside the file pack and discards that pack before loading separate model
archives. Archive counts, masked with 7fffffff, govern creation independently of
metadata counts used for freeing. Its 330c-byte workspace is 33*33*12. A zero
retention flag resets settings and decodes the packed map; all loads request
1,024 row-major UpdateTrialTerrainCell calls. That 8004f4ac implementation remains
unrecovered and supplied in tests.

Full cleanup releases source models, their archive, object models/archive when
object count is nonzero, nonnull workspace/scratch, and generated chunks. Theme
cleanup shares the source-model ownership but frees workspace unconditionally
and retains scratch/chunks. Counts are signed, archives are not nulled, and a
zero object count skips its archive even if allocated. Generated chunks free
their header, reload their model pointer, free the instance, clear the slot and
finally clear chunk count. Both model and chunk loops consult live counts.

Decoder bytes retain low-six-bit indices and high-two-bit rotations. Definitions
supply heights/actions; first matching terrain group/entry supplies model and
variant bytes, otherwise both become zero. Lookup uses source-model count, not
the separately loaded group count, and does not cap group entries at eight.
Placement kind ff is skipped. Active placements publish their index, remove an
object if present and replace invalid terrain when object-height byte >=6,
action group is 5000 or no 0431 bits are set. Replacement uses the low byte of the
first group's first tile, keeps rotations and performs the original definition
reloads. Duplicate cells retain the final placement index but count every active
record. Coordinates are unsigned and unclipped. Packed input aliasing the output
is first erased by memset. These quirks are preserved, not repaired.

`tools/check_trial_map_resources.py` uses synthetic files with actual hashed pack
entries, guarded globals and a 256-KiB owned heap. Retail, rebuilt and 220
independent units (217 exact executable units including one assembly body, plus
three drafts) agree in 218 cases/operations: 110 lookup, nineteen full decodes,
28 loads, 44 cleanups and seventeen chunk releases. Twenty-four loads are twelve
two-cycle sequences that carry heap contents and surviving state. Cases cover
all tested action/height combinations, duplicate and out-of-grid placements,
input/table/output aliasing, signed counts, the ninth group entry, absent/negative
model counts, two-byte-aligned metadata, layout retention, narrow theme/flag
transport, texture sync deferral, already relocated archives, callback count
changes and chunk-model pointer replacement after header release.

The scalar oracle never invokes a newly recovered function. Previously verified
allocator, model and TIM routines supply its leaf results. File acquisition and
VSync registration, GPU uploads/sync and terrain-cell construction are supplied;
actual formatting, packed lookup, pack management, bundle relocation, parsing,
model initialization, decoding and cleanup execute. Complete owned state, event
order/payloads and returning ABI are checked. Per-build observations include
40,046 terrain lookups, 39 decodes, 56 pack operations, 224 file requests, 84
supplied disc reads, 105 TIM loads / 157 uploads, 274 model creates, 337 model
frees and 28,672 supplied cell-builder requests. The checks establish CPU resource
behavior, not disc/device behavior, complete generated terrain or ordinary play.

The terrain regression also passes its 3,313 helper cases and 36 integrated
lifetimes with 223 independent units. Required check-all passes all thirteen
images; test passes 34 tool tests and 233-file Python lint/format checks. Trial is
307 exact C functions / 120,696 text bytes / 216 C units, plus unchanged 574
read-only and 108 assembly bytes. Its reviewed partial inventory is 331 entries
(307 C, one assembly, 23 drafts); global exact C is 880 image-local functions /
441,660 text bytes / 654 units. Main remains 479 exact C and 35 drafts. Next are
the height helper at 8004f47c, terrain-cell construction at 8004f4ac, generated
terrain building from 8004d078 and the complete 80050c68 map/object path. All
remaining images, matching gaps, full inventories/SDK/data audits, indirect
reachability and ordinary-play verification remain open.
The TSV's reviewed spans/source ownership are checked directly; the generic
inventory command does not yet support a TRIAL.EXE region. Its rejected target
does not supply a complete automated census or change the partial denominator.

## Trial terrain light heights, corner cache and face shading (2026-11-24)

Primary evidence is the same pinned Japanese TRIAL.EXE (SHA-256
`68f4ae7fcda79557719e4067f51918a2759e4976039bec6e5012d346ab957a7e`,
file base 80011800, GP 80083a44), instructions 8004f47c..80050398 and their
callers. The previous resource milestone is `a810110`. Its provisional
UpdateTrialTerrainCell at 8004f4ac is renamed UpdateTrialTerrainLighting after
tracing its outputs into the face shader at 8004fd68 and mesh caller 8004da84.
It constructs a lighting cache, not vertices or collision surfaces. The third
argument is narrowed to short; theme loading passes zero, while the 8004f194
caller passes one to enable brightness variation.

Read-only reference revisions are unchanged:

- `../tenchu-decomp` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`:
  `src/trial.exe/BuildTrialTerrainModel.c` (corner lighting before face creation),
  `GetTrialTerrainHeight.c`, and `terrain_geometry.h` were consulted. T1 uses
  different terrain kinds, height handling, corner flags and RNG rules. No T1
  implementation or symbol identity is assumed to match T2.
- `../tenchu-shinobi-gaisen-pc` at
  `c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
  `docs/tenchu2-sandbox.md`: trial/editor terrain remains outside that importer.
- `../tenchu-decomp-glitch-research` at
  `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`,
  `reference/ghidra_types.h`: the TrialTerrain/Shade/Lighting search supplied no
  corresponding T2 structure identity.
- `../tenchu-viewer` at `677cdc1f37710eec17b0479e7714dc3be09f2003`,
  `PROVENANCE.md`: Gaisen-derived metadata is not T2 lighting evidence.

GetTrialTerrainLightHeights at 8004f47c / 48 compiles exactly. The nine direct
calls are 8004f550, 8004f56c, 8004f588, 8004f5a8, 8004f5f4, 8004f610, 8004f62c,
8004f674 and 8004f6b8. Its sequential halfword stores preserve alias effects:
publish the high byte, load the live low byte, publish high+6, then low and 6-low.
Both final values fit signed shorts, but intermediate writes can affect the
source when outputs overlap cell fields.

UpdateTrialTerrainLighting at 8004f4ac / 2,236 has direct calls at 8004cb94 and
8004f194, plus mapmake calls at 800cd62c and 800ce844. Its complete C draft emits
2,176 bytes with the same 184-byte frame; cached level reads and the combined
bank-selection expression produce different instruction scheduling/length.
ShadeTrialTerrainFace at 8004fd68 / 1,584 is called at 8004da84 with a 28-byte
face stride and the cell's lighting-cache base. Its complete draft emits 1,548
bytes with the same 40-byte frame; metadata extraction/register scheduling still
differs. Neither draft contributes to exact C coverage. Whole-image scans of
trial and all three overlays found no aligned stored pointers to these entries
and no other direct calls. Indirect reachability is still open.

New data bindings retain raw image ownership:

| Binding | Address | Reviewed layout |
| --- | --- | --- |
| TrialTerrainLightHeights | 8007a1ac | Eleven signed halfword levels |
| TrialTerrainLightMaskOffsets | 8007a1c4 | Sixteen signed mask corrections |
| TrialTerrainLightBase | 8007a1e4 | Eleven brightness bytes |
| TrialTerrainSlopeShadeCorners | 8007a1f0 | Two sets of four three-corner rows |
| TrialTerrainShadeCorners | 8007a220 | Twelve four-corner halfword rows |
| TrialTerrainShadeLevels | 8007a280 | Two eight-entry halfword channel maps |

TrialTerrainWorkspace remains GP+430, now typed as twelve-byte records containing
eleven shade samples and an unresolved trailing byte. Construction allocates
33*33 records. The lighting body writes four records per cell and leaves their
trailing bytes untouched. The fixture supplies explicit owned table values and
checks adjacent bytes; no extracted binary tables or assets are committed.

The center is sampled first, then left/upper-left/lower-left, right/upper-right/
lower-right, upper and lower neighbors when the original 0/31 edge tests allow
them. Coordinates are narrowed to short. Per-corner height pairs are cached,
while action/rotation fields remain live. Sample indices 0..5 use high-byte+6
heights; indices 6..10 use 6-low-byte heights. Above/equal masks retain slope bit 2
and rotation-specific corner rules. Two nonzero masks contribute -32; isolated
mask 1/8 contributes +48, while 2/4 contributes -32. The sixteen-entry correction
and level base complete the clamped shade value.

Variation runs only for mask 15 or empty-above/full-equal cases. One rand call
tests modulo six, then a second draw reduces brightness by 16 plus its remainder
modulo base>>2. The real RNG at 80071d80 updates 800cbe38. The original brightness
table has nonzero divisors; a deliberately malformed zero entry verifies the
unchanged MIPS division trap and pre-trap RNG state. Missing edge neighbors keep
null pointers and zero height pairs. When the zero level compares equal, action
and rotation reads go through address zero. Owned low-RAM fixtures preserve the
original behavior; no claim is made about ordinary reachability under other
tables or portable C behavior under a different compiler.

Face metadata uses bank bit 15, height bits 12..14 and kind bits 9..11 of the
texture-page halfword. Kind 4/5 uses rotated corner rows, with the first rotation
unmasked and the later indices wrapped. Slope offsets affect the last two shades.
Other kinds use bank-specific corner/channel rules; certain first-bank slopes
write three shades and retain the fourth. Channel indices can go below zero into
adjacent table storage. Writes affect only the first byte of each shade pair.
Sample/table aliases are read sequentially, and fields outside those bytes remain
unchanged. Names are descriptive T2 identities, not recovered debug symbols.

`tools/check_trial_terrain_lighting.py` has scalar oracles for all three new
routines and runs retail, rebuilt and 223 independent units (218 exact executable
units including one assembly body, plus five drafts). All 2,220 helper cases
pass: 35 height aliases/conversions, 2,144 face cases, forty lighting neighborhoods
and one division trap. Cases span all eight kinds/heights and both banks, matching
and mismatching slope heights, normal and unmasked rotations, retained triangle
bytes, cache/channel-table aliases, low-RAM edge fields, live query/global
changes, short transport, RNG and clamping. Trap cases check pre-trap state and
ordered callbacks; normal cases also verify returning ABI.

Four carried theme load/free lifetimes execute the real lighting cache for all
1,024 cells, then consume those samples in 32 face-shading calls. They retain
actual formatting, pack lookup/management, relocation, model/TIM processing,
decoding and cleanup. Previously verified heap/model/TIM components support the
resource oracle; none of the new routines serve as their own oracle. Compared
state includes guarded metadata, cache records, models and the complete 256-KiB
owned heap. Per-build totals are 35,620 height calls, 2,176 face calls, 4,137
lighting entries, 181,984 clamps and 248 RNG draws. File acquisition/VSync
registration and GPU transport remain supplied. Mesh creation, rendered output,
actual device behavior and ordinary play are not established.

The original resource checker still passes all 218 cases/operations with 221
independent units after its optional callback/supplied-boundary extension.
Required check-all passes thirteen exact images; test passes 34 tool tests and
234-file Python lint/format checks. Exact C is now 881 image-local functions /
441,708 text bytes / 655 units. Trial is 308 C functions / 120,744 text bytes /
217 C units; its read-only/assembly spans are unchanged. The partial reviewed TSV
has 334 entries (308 exact C, one assembly, 25 drafts). Main remains 479 exact C
and 35 drafts. No sibling repository, asset, binary, RAM capture or generated
output is modified or committed.

Next are candidate mesh spans 8004d078..8004df98, 8004df98..8004f150,
8004f150..8004f30c and 8004f30c..8004f40c, followed by collision construction
around 80050398..80050cac. These return-delimited research boundaries still need
full review. Complete geometry/resource/placement integration, matching gaps,
all other images, full inventories/SDK/data/indirect audits and ordinary play
remain required for the active multi-image goal.


## Trial terrain faces and build/draw wrappers (2026-11-24)

The sole implementation authority is hash-checked Japanese TRIAL.EXE and its
hash-checked mapmake overlay. No T2 debug symbols are known. New names describe
reviewed T2 behavior. Read-only references, with no sibling modifications:

- `../tenchu-decomp` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
  `src/trial.exe/BuildTrialTerrainModel.c` and `terrain_geometry.h`: conceptual
  terrain/face construction, but different vertex rings, TMD face formats and
  allocation/ornament construction. No T1 body or table is imported as a T2 match.
- `../tenchu-shinobi-gaisen-pc` at
  `c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
  `docs/tenchu2-sandbox.md`: its campaign importer excludes trial/editor stages.
- `../tenchu-decomp-glitch-research` at
  `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`,
  `reference/ghidra_types.h`: the TrialTerrain/TerrainFaces search provides no
  corresponding T2 identity or structure declaration.
- `../tenchu-viewer` at `677cdc1f37710eec17b0479e7714dc3be09f2003`,
  `PROVENANCE.md`: its metadata comes from Gaisen, not this T2 image.

Existing project sources `nonmatching/game.exe/map_draw.c`,
`src/game.exe/map_visibility.c`, `model_coordinates.c`, `map_model_init.c`,
`include/model.h`, `include/model_draw.h` and the trial resource/lighting fixtures
supply previously verified model, field, heap and callback context. Exact byte
comparison proves the two new wrappers; the face draft is checked independently
against original instructions and a separate scalar oracle.

| Function | Retail span | Source status | Direct callers |
| --- | --- | --- | --- |
| PrepareTrialTerrainFaces | 8004d078 / 3,872 | Complete draft, emits 3,696 | trial 8004ed30; mapmake 800cea6c |
| BuildTrialTerrainModels | 8004f150 / 444 | Exact C | trial 80049a00 |
| DrawTrialTerrain | 8004f30c / 256 | Exact C | trial 80049d18 |

A whole-image aligned-word scan of trial and its three overlays finds no stored
pointers to those entries, BuildTrialTerrainChunk or UpdateTrialTerrainVisibility.
Direct calls to the latter two are 8004f21c and 8004f324. This is direct-reference
evidence, not a completed indirect-call audit. BuildTrialTerrainChunk at 8004df98
and UpdateTrialTerrainVisibility at 80051bf0 are bound for callers and fixtures
but remain unrecovered and outside the reviewed-source census.

Face preparation takes a 28-byte face array and signed-short column, row, count
and mode. Its original 136-byte frame includes otherwise unread per-bank nonzero
flag stores at stack+20..2f (hex); the current scalar draft uses a 104-byte frame.
These stores and the instruction/register differences remain unresolved matching
work. No compiler-only local padding or source barriers are added.

North/south/west/east neighbor processing caches two height limits per side. The
upper band uses high-byte heights with slope adjustments, the lower band uses
low-byte heights. Neighbor sides are active if both adjusted upper heights or
both lower heights are nonzero. Equal action/height/rotation slopes cancel their
adjustment only for the original direction-specific parity. Out-of-map tests are
the original exact 0/31 comparisons. The cache base is captured once before the
face-shader loop; neighbor limits are also retained when callbacks later change
the grid. Face culling and merging still read live cell fields and flags.

The draw mode becomes 6 for nonzero mode without action mask 4f8, otherwise 0
for bit 8 or 3. All faces are shaded before any preparation pass. Top kind 4,
level zero and exact action 8/128 change their U coordinates by alternating
+63/-63 when tick bit 5 is set. Mode zero clears page bits 5/6; other modes remove
selected upper-bank faces by zeroing all four offsets. Covered side faces and
lower-bank faces at the corresponding map boundary are removed.

TrialTerrainMergeFaces is the live signed halfword at 80083e8a / GP+446; its data
ownership remains raw. It enables original odd-band merges. Upper-bank slope
cases address previous faces three or four records back and preserve asymmetric
shade/UV/offset writes. Other upper-band cases extend the face four records back.
Lower-bank cases read four records ahead, extend the current face and clear the
future one. These are unconstrained pointer-relative writes; no artificial array
bounds or triangle conversion is introduced. Fixtures own the preceding/following
records and compare them as output, including cell/cache overlaps.

The exact build wrapper performs 1,024 variation-enabled lighting calls then
sixteen chunk requests in row-major order. Root X/Z translations use
(column*8-12)*2000 and (12-row*8)*2000; existing root components are retained and
UpdateModelPart executes. Chunk count resets after lighting and increments as a
live halfword after each transform. The exact draw wrapper supplies the current
depth limit shifted left four to DrawMapObjects after visibility, sets mode 3,
walks sixteen live slots and ignores draw return values. It then performs eight
real RNG calls and writes a0c000 | (rand()%64+192) to entries 248..255 of the live
CurrentModelColors pointer.

`tools/check_trial_terrain_faces.py` passes 687 standalone cases and four carried
load/build/draw/free lifetimes in retail, rebuilt and 226 independent units
(220 exact units including one assembly body, plus six drafts). Standalone cases
are 108 full batches, 512 focused merges, 48 slope-neighbor cases, fifteen short
transport cases and four alias/live-state cases. The integrated lifetimes retain
resource setup and actual decoding/lighting, then consume that cache in eight
128-face batches. Callback mutations exercise short count overflow, cached versus
live fields, a duplicated later draw slot, retained rejected signatures and
color-table/seed replacement during RNG. State checks include guarded metadata,
faces and cache records, models, the full owned 256-KiB heap, callback order and
returning ABI. No new routine serves as its own oracle.

Per-build totals are 695 preparation calls, 21,526 face-shader calls, 8,192 lighting
entries, 70,688 height queries, 360,448 clamps, 45,845 RNG calls, 64 chunk requests,
196 model transform updates, 42 model submissions, 108 model releases and four
complete cleanups. Model instances supplied by the unrecovered chunk boundary
are owned stand-ins made with the previously verified constructor. Actual chunk
vertex/face generation, visibility, final object/model drawing and file/GPU
transport remain supplied boundaries. These checks do not prove generated meshes,
rendered output, device behavior, source completion or ordinary play.

Required check-all passes thirteen exact images; test passes 34 tool tests and
235-file Python lint/format checks. Trial exact C is 310 functions / 121,444 text
bytes / 219 units, plus unchanged 574 read-only and 108 assembly bytes. Its
reviewed-source inventory is still partial at 337 entries (310 exact C, one
assembly and 26 drafts). Global exact C is 883 image-local bodies / 442,408 text
bytes / 657 units. No game data, capture, disassembly or generated build output
is committed. The remaining chunk builder and visibility source, collision
construction, matching gaps, other images/modules and whole-game audits/runtime
evidence remain work under the active complete-decompilation goal.


## Trial terrain chunk construction and header identity (2026-11-24)

BuildTrialTerrainChunk is recovered from hash-checked Japanese TRIAL.EXE at
8004df98..8004f150 / 4,536. Direct caller 8004f21c is the now-exact full-map
coordinator. The prior whole-image reference scan found no other direct caller
or aligned stored pointer in trial or its three overlays; indirect reachability
is still an open audit. The complete C draft emits 4,524 bytes with a 1,672-byte
frame; retail uses 1,680. The twelve-byte size gap is not a count of differing
instructions: register allocation, spill offsets and scheduling also differ.
The body remains outside exact C coverage. No compiler-only padding or barriers
are introduced.

Read-only sibling sources and verified revisions:

- `../tenchu-decomp`, `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
  `src/trial.exe/BuildTrialTerrainModel.c` and `terrain_geometry.h`. T1 allocates
  separate vertex/primitive arrays, uses a different face format and adds
  ornaments. Its construction and compaction are conceptual context; no T1 body,
  type identity or table is asserted to be an instruction match for this T2 body.
- `../tenchu-shinobi-gaisen-pc`,
  `c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
  `docs/tenchu2-sandbox.md`: the campaign importer excludes trial/editor stages.
- `../tenchu-decomp-glitch-research`,
  `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`,
  `reference/ghidra_types.h`: TrialTerrain/TerrainVertex search supplies no T2
  type or symbol evidence.
- `../tenchu-viewer`, `677cdc1f37710eec17b0479e7714dc3be09f2003`,
  `PROVENANCE.md`: its Gaisen metadata is not a T2 identity authority.

Existing project `src/shared/memory.inc`, `src/game.exe/model_create.c`,
`model_coordinates.c`, `include/model.h`, `include/geometry.h` and the trial
resource/face/lighting sources provide verified component context. No sibling
repository is changed. All new geometry is scalar C derived from T2 accesses.

The temporary vertex layout is twelve bytes: an eight-byte SVECTOR followed by
a pointer to another temporary record. The pad halfword starts with the source
value, becomes a keep/drop flag on unshared records, then becomes the packed
index on emitted records. Allocations use the header's signed-short vertex count;
iteration uses the first part's signed 32-bit count, preserving their distinction.
The source model is selected by the cell's terrain byte, not terrain_model or
terrain_variant. Its root transform is not used to generate these vertices.

The scratch vertex at 1f800000 retains source Y/pad. X/Z sign tests select one of
four corners; zero X is nonnegative and zero Z is nonpositive. The cell rotation
is added and masked to two bits. Short corner values are then offset by
x*2000-7000 and 7000-z*2000. The tables are copied separately for every vertex.
The first pass performs 64 allocations and zero-fills them in row-major order.
A separate allocation reserves header, rounded total vertices and total faces.

New or corrected data bindings remain raw-owned:

| Binding | Address / extent | Evidence |
| --- | --- | --- |
| TrialTerrainChunkBounds | 80012e14 / 16 | Four cached signed words: min/max X, min/max Z |
| TrialTerrainCornerX | 80083e94 / 8 | Four signed X halfwords copied per vertex |
| TrialTerrainCornerZ | 80083e9c / 8 | Four signed Z halfwords copied per vertex |
| TrialTerrainHeaderTemplate | 800c0080 / 32 | Complete one-part ModelHeader copied at 8004f0c0..8004f0fc |

The first three tables contain (-8000,8000,-8000,8000),
(-1000,1000,1000,-1000) and (1000,1000,-1000,-1000), respectively. Fixtures supply
these explicit scalar values and exercise alternate/wrapped values; no extracted
binary table is committed. The last binding replaces provisional TrialMapSettings.
Loader writes at template offsets 6 and 22 are part_count=1 and parent=-1. Its
C source now uses those named fields; the size remains 1,384 bytes. Header counts,
face offset, first-part count and vertex offset are replaced after compaction;
other template fields remain live and are then consumed by CreateModelInstance.

Sharing searches left then above, comparing the packed X/Y word and signed Z.
The first match in each neighbor wins. Above still runs after a left match and
can replace the current link. A neighbor without a link is marked keep=2;
otherwise its existing link is copied without a recursive walk. Retention flags
on earlier candidates are not undone. A shared current record keeps its copied
pad; source pad 2 therefore can produce an extra output vertex. The first tile
has an explicit seed path; the remaining unshared records apply intermediate
Y/height, outer-boundary and action-2/action-4 slope rules. Removed records retain
flag 1, which is still used if a later surviving face references them directly.

Retained records are numbered and copied through the scratch vertex; capacities
and final counts round to multiples of three with signed-short remainders. The
rounded spare vertex slots retain their allocation's zero fill. Face preparation
sets TrialTerrainMergeFaces=1 once per chunk, copies each tile into a 44-face local
array and calls PrepareTrialTerrainFaces at 8004ed30 with mode zero. This flag
can be changed by later callbacks and is not reset per tile. Prepared faces copy
to scratchpad 1f800008. All-zero offsets skip output; exactly -1 as the fourth
offset selects a triangle, unlike the broader negative test used by some render
paths. Each offset is arithmetically shifted by three to select a temporary
record, then its own or linked pad becomes the new byte offset. No repair or new
index clamp is added.

All 64 temporary allocations are freed before vrealloc at 8004f09c and vmemoryGC
at 8004f0a4. The compacted allocation receives the live 32-byte template and
relative data offsets before CreateModelInstance at 8004f118. Actual allocator,
compaction, relocation and constructor instructions execute in the new checker.
The old resource fixture only gains optional owned terrain-model input and a
header-binding rename; its default 218 cases/operations still pass with 223
independent units and unchanged callback totals.

`tools/check_trial_terrain_mesh.py` runs retail, rebuilt and 227 independently
linked units (220 exact executable units including one assembly body, plus seven
drafts). Twelve standalone chunk/free cases cover uniform/mixed/empty inputs,
all rotations, copied pad 2 and 73, intermediate heights, short-wrapped and negative
origins, negative face/first-part counts with sufficient owned capacity, maximum
44-face local input, two-byte-aligned vertices/faces, zero-sign source corners,
short coordinate overflow, and live corner/bounds/action/merge/header changes.
Bounds are checked as a cached snapshot; the header is checked after compaction.
The full generated data, scratchpad and heap agree with a separate scalar oracle.

Four carried lifetimes load synthetic terrain-model archives, decode or retain
the layout, build all sixteen chunks with actual lighting and geometry, run the
draw wrapper and free everything through FreeTrialMap. The previous chunk-result
stand-in is removed in this companion. Each generated allocation/instance is
carried into its real cleanup. Per-build observations are 76 chunk entries,
4,864 preparation calls, 9,600 face-shader calls, 5,048 allocations, 76 resizes,
76 compactions, 104 model creations/releases and 376 transforms. Both lighting
passes account for 8,192 entries, 70,688 height queries, 360,448 clamps and 69,737
RNG calls including drawing. Ordered callbacks, returning ABI, guarded input/cache
and model records, the full 256-KiB heap and all 1,024 scratchpad bytes agree.

The scalar chunk oracle uses only previously verified heap/model/TIM leaf
components; the new body never supplies its own expected result. Frame-local
face addresses are normalized, but complete face bytes are observed at the
prepare/shade entries and resulting mesh/heap output is compared. Actual frame
layout and untouched local-stack contents remain part of the matching gap.
Visibility, final object/model drawing and file/GPU transport remain supplied.
This is owned CPU mesh evidence, not rendered output, ordinary play, a complete
source audit or proof about all malformed inputs.

Required check-all passes thirteen exact images. Test passes 34 tool tests and
236-file Python lint/format checks. Exact counts remain 883 image-local C
functions / 442,408 text bytes / 657 units globally and 310 C / 121,444 text bytes /
219 units in trial. The partial reviewed trial inventory is now 338 entries:
310 exact C, one assembly and 27 complete drafts. No game asset, binary, RAM
capture or generated output is committed. Visibility/screen testing, collision
construction, remaining matching gaps, other images and full audits/runtime
verification remain work under the active full-decompilation goal.


## Trial terrain visibility and screen sampling (2026-11-24)

This increment starts from local revision `4dc42d1` and the hash-checked Japanese
TRIAL.EXE recorded in config/images.json. Retail instruction comparison proves
both recovered bodies exactly under the existing pinned compiler/translator:

| Body | Retail span | Source | Evidence |
| --- | --- | --- | --- |
| IsTrialTerrainOnScreen | 80050cac..80051b20 / 3,700 | src/trial.exe/terrain_screen.c | Caller 80051dd8; twelve calls to SDK projection helper 80063470 |
| UpdateTrialTerrainVisibility | 80051bf0..80051e40 / 592 | src/trial.exe/terrain_visibility.c | DrawTrialTerrain caller 8004f324; length call 80051d58 and screen call 80051dd8 |

A direct-call and aligned-pointer scan of the full trial executable and its
mapmake/datamng/menulay overlays finds only the stated screen/visibility callers,
with no aligned stored entry pointers. This is supporting identity evidence,
not a complete indirect-call audit. The screen body retains its 40-byte frame;
visibility retains its 88-byte frame and the reviewed inline GTE matrix loads.

The closest source candidates are this repository's src/game.exe/map_screen.c,
map_visibility.c and map_distance.c at `4dc42d1`. The main screen routine supplied
the projection macros and sample-shape hypothesis; trial instructions establish
the fixed vertical extents and component assignment order independently. The
visibility loop is a trial-specific sixteen-slot traversal with different
thresholds. Names reflect verified T2 callers/data, not unavailable debug symbols.

Sibling references were consulted read-only at these unchanged revisions:

- ../tenchu-decomp at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`:
  src/trial.exe/DrawTrialTerrainChunks.c and PreviewTrialTerrain.c. T1 projects
  chunk centers, sorts retained chunks by depth and selects alternate TMD
  decoders. It is a conceptual renderer reference, not the T2 algorithm or ABI.
- ../tenchu-shinobi-gaisen-pc at `c3bbf1f12635002f6675aaee298b5d48813cbf2e`:
  docs/tenchu2-sandbox.md explicitly leaves TRIAL/editor-built stages unported.
- ../tenchu-decomp-glitch-research at
  `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`: reference/ghidra_types.h has no
  matching trial visibility type or symbol identity.
- ../tenchu-viewer at `677cdc1f37710eec17b0479e7714dc3be09f2003`:
  PROVENANCE.md describes Gaisen metadata and runtime-owned assets; it does not
  establish T2 visibility behavior.

New bindings are MapScreenLimitX/Y at 800842f0/800842f2, the halfword-pair
TrialTerrainScreenLimits table at 8007a2a0, and ProjectThreeVerticesGte at
80063470. The observed six pairs are (284,227), (280,224), (274,219), (266,213),
(256,204), (240,192). The current visibility thresholds select only rows four
and five; wider table ownership and SDK source recovery remain separate work.
No table data span is promoted to C ownership in this increment. Existing
CameraReferenceView at 80089d80, MapViewRotation at 800ca750 and generated-model
slots at 800c00a0 are independently confirmed by the body accesses.

Visibility clears every model header signature before any testing, independent
of TrialTerrainChunkCount. It loads zero translation and the map-view rotation
through the existing SDK inline macros, then caches the wrapped signed limit
(ModelDepthLimit << 4) + 15000. All sixteen model slots are revisited in row order.
Each slot reloads the camera and root translation, uses signed wrapped differences
and abs behavior, and calls the existing exact map length copy only after all
three component tests pass. The square-root rescaling and wrapped arithmetic
remain unchanged.

A retained distance below 25000 selects limits 480/384; above 32767 selects
213/170. Otherwise ((distance >> 12) & 7) - 2 indexes the halfword pairs. Deltas
are narrowed to signed shorts for screen testing. The returned short is sign
extended into a header signature, reloading that header from the cached model
after the predicate. Depth limit is cached, camera and table reads are live,
and duplicate slots/signatures do not suppress later tests.

Screen sampling writes 36 SVECTOR positions into scratchpad 1f800000: the center,
eight inner corners at +/-4000, and nine points on each outer Z plane at zero,
-8000 and +8000. Outer X/Y extents are +/-8000. Coordinates wrap to signed short;
all source pad words remain untouched. The predicate snapshots the global limits
to scratch halfwords 1f80012c/1f80012e and retains fixed extent words 4000/8000 at
1f800130/1f800132. All positions are initialized before the first projection.
Twelve SDK RTPT groups transport vertices through real COP2 loads and store their
XY triples at 1f800120. The first point within both inclusive absolute limits
returns one; exhaustion returns zero. Depth and GTE flags are not tested. Global
limits stay cached, while the scratch copies and later sample inputs remain live.

The new tools/check_trial_terrain_visibility.py reuses the mesh/resource/lighting
oracles and the existing tools/check_model_vertices.py projection transport.
Sample construction has an independent Cartesian-product oracle inherited from
tools/check_map_screen.py. Visibility has a separate scalar state/order oracle;
only the already checked SDK SquareRoot0 supplies its component result. The new
bodies never supply their own expected answers. Original, rebuilt and independently
linked C execute actual visibility, screen CPU logic and matrix/COP2 transport.
The fixture supplies RTPT results, rather than claiming a complete GTE arithmetic
or rendered-output check. Dedicated callback-only cases separately check signed
short predicate returns; full mesh lifetimes use the actual predicate.

The screen checks pass 124 cases: all 36 early-exit locations, full rejection,
inclusive and negative limits, extreme input narrowing, zero/negative/arbitrary
depth replies, randomized triples and live global/scratch/sample mutations.
The 150 visibility cases exercise each axis around component/distance cutoffs,
short and signed-int boundaries, three depth limits, negative/wrapped depth,
count-independent traversal and live depth/camera/table/slot/header changes.
A matrix mutation checks which control words were already loaded versus reloaded.
Full scratchpad, guarded view/table/model/header state, GTE control writes,
projection input bytes, ordered callbacks and returning ABI are compared.

Four complete theme load/build/draw/free lifetimes also pass with actual chunk
construction and visibility. The mesh lifecycle now accepts explicit state and
oracle factories, retaining its existing defaults. The new run links 229 units:
222 exact executable units (including one assembly body) and seven drafts. It
executes 64 chunks, 4,096 face-preparation calls, 6,144 face shaders, 92 model
constructions/releases, 154 visibility updates, 1,837 screen entries and 12,504
projection triples. The complete 256-KiB heap and 1,024-byte scratchpad, metadata,
cache/view/model records and transport observations agree in all three builds.
Final model/object submission, device transport and RTPT arithmetic are supplied;
rendered output and ordinary play remain unproven.

Required check-all passes all thirteen exact images; test passes 34 tool tests
and 237-file Python lint/format checks. This adds 4,292 exact C bytes / two units:
885 image-local C functions / 446,700 text bytes / 659 units globally, and trial
312 exact C / 125,736 text bytes / 221 units. Trial's 574 read-only and 108 assembly
bytes are unchanged. The partial reviewed TSV is 340 entries: 312 exact C, one
assembly and 27 drafts. No generated output, game binary, asset or capture is
committed.

Follow-up boundary review also corrects earlier planning language: 80050c68 is a
JAL to InitTrialMapObjects within the 80050b94..80050cac coordinator, not a function
entry. The preceding count and node-emission bodies start at 80050398 and 8005046c.
The coordinator allocates/clears sixteen-byte records, emits sixteen chunks,
initializes objects, then calls the still-unreviewed 8002e430 dependency. Those
three collision builders are next; this correction does not add recovered source
or function coverage for them.

For that follow-up, ../tenchu-decomp/src/trial.exe/BuildTrialCollisionMap.c was
also read at the same `78c1d9725eb5bd7da87b974ab87a3395f36619d8` revision. Its
level-indexed collision format is a candidate conceptual reference, not a T2
layout proof. Initial T2 dependency inspection identifies 8002e430..8002e680 /
592: it clears a 272-byte map at 800b87a0, installs CurrentTerrain, sets origins
-3200/-3200, dimensions 4x4 and cell size 1600, then partitions the ordered node
stream through helper 8002e0c0. Full recovery and independent cases for both
remain next work; these observations are not added to the reviewed TSV yet.


## Trial collision-node generation, grouping and publication (2026-11-24)

This increment starts at local revision `477de5a` and uses the hash-checked JP
TRIAL.EXE identity in config/images.json. Five reviewed source bodies are added:

| Body | Retail span | Result |
| --- | --- | --- |
| CountTrialTerrainNodes | 80050398..8005046c / 212 | Exact C, src/trial.exe/terrain_node_count.c |
| BuildTrialTerrainNodes | 8005046c..80050b94 / 1,832 | Complete draft, nonmatching/trial.exe/terrain_nodes.c; 1,792 bytes, 40-byte frame versus 32 |
| BuildTrialCollisionMap | 80050b94..80050cac / 280 | Exact C, src/trial.exe/terrain_collision_build.c |
| PublishTrialCollisionMap | 8002e430..8002e680 / 592 | Complete draft, nonmatching/trial.exe/terrain_publish.c; full size/frame, three differing words |
| InitTrialTerrainCell | 8002e0c0..8002e430 / 880 | Exact C, src/trial.exe/terrain_cell.c |

Direct callers are 80049ac4, 80050bc0, 80050c1c, 80050c74 and 8002e604 for the
coordinator, counter, emitter, publisher and cell helper respectively. A full
trial/mapmake/datamng/menulay direct-call and aligned-pointer scan finds only
these callers and no stored entry pointers. The previous correction stands:
80050c68 calls InitTrialMapObjects; it is not a separate function entry. This
scan does not replace the eventual indirect-call and full-region audits.

The fixed runtime TrialCollisionMap is 272 bytes at 800b87a0: the existing
sixteen-byte TerrainMap header followed by sixteen TerrainCell records. The
existing TrialTerrainBuildScratch global at 80083e78 is now typed TerrainNode *;
its address, allocation and existing cleanup behavior are unchanged. Its contents
are retained collision nodes, not temporary geometry vertices. Existing
TrialMapLayout, TrialObjectDefinitions and CurrentTerrain bindings are confirmed
by the new bodies. No static data, BSS allocation or raw span is newly owned by C.

Sibling sources were consulted read-only at unchanged revisions:

- ../tenchu-decomp `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
  src/trial.exe/BuildTrialCollisionMap.c and terrain_geometry.h. T1 supplies a
  conceptual collision/slope reference, but serializes level-indexed data and
  merges surfaces differently. Its implementation is not copied as T2 proof.
- ../tenchu-decomp-glitch-research
  `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`, reference/ghidra_types.h:
  AreaNodeType has the candidate eight-short node shape. Its NodeIndexType differs
  from T2's TerrainCell, so the T2 metadata fields are established by original
  writes and the already recovered GetTerrainHeight consumer.
- ../tenchu-shinobi-gaisen-pc `c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
  docs/tenchu2-sandbox.md: TRIAL/editor stages remain unported there; the campaign
  collision description is supporting context, not a trial implementation.
- ../tenchu-viewer `677cdc1f37710eec17b0479e7714dc3be09f2003`, PROVENANCE.md:
  Gaisen metadata/ownership evidence, not T2 identities or ordinary-play proof.

Local consumers and fixtures reused from `477de5a` are include/terrain.h,
src/game.exe/terrain_height.c, the existing trial placement/footprint/shading C,
and tools/check_trial_map_loading.py / check_trial_map_terrain.py. New names are
based on the verified T2 call/data path; no T2 debug-symbol attribution is made.

The count is capacity, not an emitted-record total. It uses action-mask precedence
0x30 -> three, else 0x88 -> two, else one for every cell. A nonempty object adds one
when its signed flags have a low nibble and are not exactly 3, or its high group
is 0x1000/0x2000. Emission has different branch priorities and can omit records.
The coordinator allocates and clears capacity * 16, carries one node cursor across
sixteen chunk calls, then passes the original capacity to both object setup and
publication, reloading the global base between calls. Zero-filled spares remain.

Emission narrows each chunk coordinate after multiplying by eight and visits
64 layout entries. Node rectangles are in tenths of renderer units. Action bits
2/4 select signed slopes, with bit 2 taking priority; rotations zero/two use
material 0xc000, one/default use 0x8000. The 0x488 branch emits water/hazard layers
with exact action 8/0x400 exceptions. The 0x30 branch emits object/ground, a zero
height 0x100 layer, and a lower layer whose material depends on exact action 0x10.
The 0x40 branch may add an action-object layer before height 3000/material 0x400.
The remaining branch omits ground at upper heights six and above.

Object top height is upper_height * 100 + definition.height * 10 and is emitted
only through 600. Variant 0x50 skips top/kind selection. Kind 3 suppresses the
corresponding ground even if its top was too high to emit. Every emitted node
retains division -1. Combined action flags, high signed values and copied live
layout fields are not normalized into a different representation.

Publication clears the fixed map, sets origins -3200/-3200, dimensions 4x4 and
cell size 1600, and installs CurrentTerrain. Descending Z and ascending X select
only the contiguous prefix whose bounds fit the current cell, with inclusive
edge comparisons; it does not search past a rejected node. The destination map
pointer and column count are live between cell calls. Even empty cells retain
the current non-null node pointer and their seeded extrema.

The cell helper seeds minimum=700 and maximum=-400, stores the signed-short count
and original node pointer, and zeros three starts. It scans heights by signed-short
steps of 50 from that minimum through maximum, collects pointers into the original
64-slot local array, exchanges whole sixteen-byte records, then advances only by
the number matched. This differs from a general or stable sort; other heights
can remain in the residual suffix. Three quarter-range thresholds use truncating
division and successive short additions. The first node at/above each threshold
sets that start; absent starts remain zero. The exact C preserves original unchecked
capacity and wrapping, including malformed cases outside the bounded fixture.

The new tools/check_trial_collision_build.py uses independent scalar oracles for
all five bodies and reuses the existing object/footprint/shading oracle. Only the
already verified allocator implementation supplies leaf allocation/free results.
It executes retail, exact rebuilt and 233 independently linked units: 225 exact
executable units including one assembly body, plus eight drafts. No new function
provides its own expected result.

Passing focused checks comprise 128 paired capacity/emission cases, 72 cell cases
and eight publications. They cover flags/priority, ordinary/default rotations,
upper/lower bytes, short-wrapped and negative chunk origins, two-byte-aligned node
records, negative counts, all 64 pointer slots, mixed/fifty-unit/non-fifty-unit
heights, extrema seeds, rejected prefixes and a live CurrentTerrain/node mutation.
TerrainCell itself retains the original four-byte pointer alignment requirement.
Full node and metadata bytes, guards, call order and returning ABI are checked.

Six complete collision lifetimes carry flat/mixed layouts and an empty final chunk
through actual counting, allocation, emission, object/trap initialization,
footprint extension, model-face shading, sorting and publication. Synthetic model
records are owned fixture inputs. The published data then feeds 384 actual
uncached GetTerrainHeight calls at tile centers spanning chunk boundaries. A
separate node scan checks heights/slopes/masks; return values, current/last node,
node index and material caches are compared. The entire owned state is checked
before restoring only those transient query caches for actual cleanup.

Per-implementation totals are capacity 134, emission 224, cell 296, publication
14, clear 44, allocate/free 30 each, object initialization/finalization six each,
coverage eight, footprint 24, action tagging twelve, object shade four, model
shade sixteen, target selection four, extension sixteen and footprint queries
128. Six map builds and six cleanups pass with the complete 256-KiB heap and
all guarded input/map/object/model state carried forward. This is generated CPU
collision evidence; swept probes/rays, rendered output, actual device behavior
and ordinary play are not established. The fixture rejects inputs that exceed
64 collected pointers or make the short-height scan nonterminating; the recovered
C does not add such guards or claim repaired retail behavior.

Required check-all passes thirteen exact images. Test passes 34 tool tests and
238-file Python lint/format checks. Three exact bodies add 1,372 bytes: global
888 image-local C functions / 448,072 text bytes / 662 units, and trial 315 C /
127,108 text bytes / 224 units. Trial read-only 574 and assembly 108 bytes remain
separate and unchanged. Its partial reviewed inventory has 345 entries: 315 exact
C, one assembly and 29 drafts. No assets, captured memory, binaries or generated
outputs are committed. Matching gaps, larger resource/mission integration,
remaining images/modules, ownership audits and ordinary play remain open.


## Trial publication match and terrain-trigger recovery (2026-11-24)

Starting revision: `4f6d4d7`. Inputs are the hash-checked JP images named in
config/images.json; comparisons use the pinned compiler and original linked
addresses. No new debug-symbol provenance is claimed.

PublishTrialCollisionMap, 8002e430..8002e680 / 592, is promoted from
nonmatching/trial.exe/terrain_publish.c to src/trial.exe/terrain_publish.c.
The separate integer column_offset=32 closes the previous three register/add
instructions; code length and 56-byte frame match exactly. The fixed 272-byte map,
signed-short traversal, contiguous-prefix consumption and live map pointer are
unchanged. tools/check_trial_collision_build.py now obtains this body from the
exact manifest, retaining the existing independent state/oracle checks.

The updated collision checker passes 128 capacity/emission cases, 72 cell cases,
eight publications and six build/free lifetimes with 384 generated-map height
queries. Its 234 independently linked units comprise 227 exact executable units
(including one assembly body) and seven drafts. The previous call totals and
full owned heap/map/object observations remain unchanged.

GetTerrainEffect, 80043d00..80044204 / 1,284, is recovered in
src/trial.exe/terrain_effect.c. Its 48-byte frame and 64-byte compiler-generated
switch table at 80012b18..80012b58 are exact. Cases 6/7 target 80043ef0, 10/11
8004406c, 12/13 80043f94, and 14/15 80044144. The other table entries (4/5/8/9 and
16..19) target the shared return; kind 19 is handled before dispatch. This table
is generated by readable C, with no copied raw instruction/table data.

Calls at 8001d65c, 8002257c, 80023cb0 and 80024668 establish the actor-side use.
The trial executable and mapmake/datamng/menulay overlays were scanned for direct
calls and aligned stored entry pointers: only those four calls occur, with no
stored pointers found. This does not close indirect-call or whole-image audits.
TerrainEffectsDisabled at 80083e38 is a signed-short gate; existing CurrentActor,
CameraActor/CameraMode, MapObjectActionCount/Actions/DynamicObjects, rsin/rcos,
PlayActorSound and arrow/spear/smoke constructor bindings are confirmed by uses.

The local starting implementation is src/game.exe/terrain_effect.c at `4f6d4d7`,
with actor/map/terrain types and the existing trial action-update and constructor
sources. Normalized instructions and actual trial calls/data establish the
shared parts. The material must have category 0x400 and a byte index below the
signed action count. Dead actors, nonfocused actors without flag 0x100000 and
actors outside the floor/sloped interval are rejected. Height addition retains
32-bit wrap; return kinds and signed-short narrowing are preserved.

Trial-specific behavior is explicit. A kind-19 surface sets CameraMode=19 only
for the dead focused actor outside kinds 16/17, and does not select a campaign
alternate layout. Kinds 6/7 preserve other active-state bits and update the
object attacker according to first/repeated focused contact. Arrow traps compute
a horizontal direction from action.position.pad << 4 using positive sine/cosine,
shift by seven, scale by 1000 and shift by five, then set direction.pad=1. Spears
negate the trig result before shifting/scaling; smoke uses the smaller five/sixteen
scale. Only arrows write the fourth word. All live action-base reloads between
trig, sound and constructors remain in the C. Campaign cases 0..3 and 9 have no
trial activation behavior. No gameplay or arithmetic fixes are introduced.

Sibling references were consulted read-only at unchanged revisions:

- ../tenchu-decomp `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
  src/trial.exe/BuildTrialCollisionMap.c and terrain_geometry.h: candidate collision
  concepts, with a different level-indexed serialization and merge algorithm.
- ../tenchu-decomp-glitch-research
  `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`, reference/ghidra_types.h:
  candidate vector/node layouts, not T2 function identities.
- ../tenchu-shinobi-gaisen-pc `c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
  docs/tenchu2-sandbox.md: local T2 context; its scenery sandbox is not evidence
  that these trial/editor functions or mission loops have been ported.
- ../tenchu-viewer `677cdc1f37710eec17b0479e7714dc3be09f2003`, PROVENANCE.md:
  Gaisen metadata and ownership provenance, not trial runtime verification.

New tools/check_trial_terrain_effect.py reuses check_arrows.py's item/SDK oracle,
ExpectedSpear/ExpectedCloud, owned-memory/ABI helpers and the existing bounded GTE
model. It links 227 independent trial executable units, including one assembly
body. Original, exact rebuilt and independently compiled implementations agree.
The new trigger's scalar oracle uses original SDK trig for that established leaf;
the trigger never supplies its own expected outputs.

The checker passes 868 boundary cases. They cover dispatch/no-op kinds, disabled
and count narrowing, actor kind/health/focus/visibility, flat/sloped intervals and
signed overflow, angle wrapping, signed dynamic-object target indices, and live
pointer/data mutations at sine, cosine, sound and spawn boundaries. Entire owned
actor/action/object/item/collision records and guards, callback order, return
values and saved registers/GP/stack are checked.

Twenty-four carried lifetimes perform 48 actual constructors, 4,824 action-update
ticks and 48 collision/item releases. Immediate and pre-expiry activation fail;
post-expiry activation succeeds. Known fixture stack words seed the direction
padding, preserving the distinction between the arrow's explicit mode and other
traps' retained words. This does not characterize arbitrary caller stack contents.

Seventy-two additional handoffs start with sixteen owned flat node records.
Actual PublishTrialCollisionMap and InitTrialTerrainCell publish them; actual
ProbeTerrain/GetTerrainHeight then issue 360 queries at widths 0/450/9000 before
GetTerrainEffect invokes real constructors. All six trap kinds and four stored
orientations are exercised, including probes crossing cell boundaries. Expected
map metadata, probe and cache fields come from scalar flat-cell geometry. Retail
corner order and the used category-transition entry are checked against the image.
The full owned state and guards agree through final collision/item release; the
scratchpad above the probe's 256-byte stack reservation remains unchanged.
These are publication/probe/activation handoffs from owned nodes, separate from
the existing complete collision-emission fixture. Sound is supplied; there are no
new rendered-output, device, ordinary-play or complete mission-loop claims.

Per implementation, the new checker observes 1,036 trigger entries, 363 constructor
boundaries (including supplied boundary cases), 4,824 cooldown updates and 360
height queries. Of the constructor boundaries, 120 execute actual item creation:
48 in cooldown lifetimes and 72 in published-map handoffs, all followed by release.

Inspection bounds the larger setup/play loop at 80049940..8004b768 / 7,720 with a
136-byte frame. Its terrain model construction, collision construction and terrain
draw call sites are 80049a00, 80049ac4 and 80049d18. The span also includes gameplay,
pause/exit and cleanup; it is not split into an artificial setup-only function.
It has not yet been added as recovered C or a completed inventory entry.

Required check-all passes all thirteen exact images; test passes 34 tool tests and
239-file Python lint/format checks. Two exact bodies add 1,876 text bytes and one
64-byte read-only dispatch table. Global exact C becomes 890 image-local functions /
449,948 text bytes / 664 units. Trial becomes 317 exact C / 128,984 text bytes /
226 units, with 638 read-only and unchanged 108 assembly bytes. Its partial reviewed
inventory is 346 entries: 317 C, one assembly and 28 drafts. The node emitter and
other drafts, full mission integration, remaining images, ownership audits and
ordinary play remain open. No binaries/assets or generated outputs are committed.

## Trial mission/play loop and actor lifecycle

Baseline is local commit `b08ca93`. The primary evidence is the hash-verified
SLPS-03040 TRIAL.EXE in config/images.json, its complete 80049940..8004b768
instruction span and seven-entry dispatch table at 80012cf4..80012d10. The two
direct calls are at 80045570 and 8004559c. A scan of this executable and all three
trial overlays finds no other direct calls or aligned stored entry pointers;
this does not close the indirect-call/data-ownership audit. The next prologue at
8004b768 is the distinct actor-placement builder, not a cleanup branch.

Read-only comparison used
`../tenchu-decomp/src/trial.exe/RunTrialMission.c` and
`../tenchu-decomp/src/trial.exe/mission_hud.h` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`. They explain candidate objective and
timer concepts, but T2's setup, phase encoding, statistics, escort sequence,
pause/retry flow, thresholds and cleanup differ substantially. No T1 body,
layout or constant is accepted as proof. The new source is reconstructed from
T2 instructions, the established local actor/motion/terrain/item types and
verified T2 callers/data. Local src/game.exe/mission.c, tools/check_mission.py,
tools/check_actor_thinking.py, tools/check_trial_engine.py and
tools/check_trial_camera.py supply the existing mission-checking patterns,
returning ABI check, target bindings and input verification. No sibling is edited.

nonmatching/trial.exe/mission.c recovers the entire 7,720-byte function with its
136-byte frame. The draft currently emits 7,692 bytes; its 28-byte dispatch table
also differs. Neither section increases matching coverage. Init/set/free extern
names identify reviewed call interfaces; unrecovered dependencies, especially
SetupTrialMissionActors at 8004b768, remain raw coverage. LoadMotion, actor
activation, HUD, pause-image drawing and executable launching are supplied
boundaries here, not newly claimed complete source bodies.

The header prefix at 800bab18 now includes map at 204, objective flags at 206,
character option at 208 and time limit at 20a. Caller 8004554c..8004556c uses
zero for the retained character selection and otherwise subtracts one before
storing selected_character. The mission and timer code multiply the signed
20a value by thirty. The rest of the editor record, its extent and serialized
ownership remain unresolved. TrialElapsedTicks at 80083e60, remaining-enemy
count at 80083e64 and mission mode at 80083e66 are separate from the known escort
state at 80083e68. Mode one presents retry/back options; other values count down
to return. The fixed mission statistics record is 800107e0..800107f0.

Initialization preserves the original loading-step sequence, music/data-module
paths, per-character resource format and independent model/collision builder
calls. Map three initializes a texture-scroll payload while retaining its final
byte. The loop processes at most one of four changed event counters per frame,
in strict priority order: innocents add 900 ticks, combat kills subtract 150,
stealth kills subtract 450, and detections add 300 unless stealth failure is
required. Negative or wrapped-negative time clamps to zero. Dying can freeze the
published elapsed time while the frame clock continues.

Objective zero reaches actor one within strict 1800-unit X/Z bounds and equal
signed Y/1000 buckets; its separate terrain/state gates and absent dying check
are preserved. Objective one observes actor one's death state or zero health;
two observes the retained enemy count. Three observes actor one arriving at
actor two or losing that actor. Four has the 200-tick introduction, player
approach, patrol/angle readiness and final escorted arrival. Five additionally
requires item carrier zero to be the player; six requires carriers one through
three. All actor pointers and rotations retain reloads across direction/camera
calls. Success and failure scene countdowns both stop in player state nine.

Pause retains the previous mapping, waits through VSync/pad polls and restores
it. Both paused and active paths keep the signed-short sixty-tick held-reset
counter and the menu executable handoff. Manual quit differs from automatic
terrain-trigger suspension. Failure preserves modulo/RNG evaluation order even
when no alarm sound is emitted, the temporary sound-note adjustment, exact
retry/back button equality and saved outcome 255. Fade steps and cleanup order,
time publication, allocation-pointer reset and conditional menu sound reload
are retained.

src/trial.exe/mission_actors.c matches the contiguous 480-byte helper block:

- FreeTrialActorPatrols, 8004bf4c..8004bfc8 / 124, frame 32. Caller 8004b6ac.
  It frees nonnull patrol points from actor index one onward, retains pointers
  and reloads the live count after each call. It does not free the actor records.
- CountTrialRemainingEnemies, 8004bfc8..8004c0bc / 244, no frame. Callers
  80049f90/8004a37c. A zero signed-short force value skips exact multiples of ten;
  other ticks scan actor indices one onward, excluding kind groups 10/60, kind
  ed for objective zero, and nonpositive health. The counter is a signed short.
- StopTrialActorThinking, 8004c0bc..8004c12c / 112, no frame. Callers
  8004a218/8004a278. It assigns IgnoreActorInput to the player's first handler,
  then clears flag 16 and assigns that same slot on each counted actor. Other
  handlers and flags remain intact.

The complete executable/three-overlay scan finds no additional direct callers
or aligned stored entry pointers for these helpers. The independent source
fixture links both the draft and the exact helper unit at separate addresses,
including the relocated seven-way dispatch table. Original, rebuilt and source
execution agree in 330 helper cases and 94 complete mission scenarios / 26,356
frames. Another 154 cases include 125 bounded entry-to-input checks, 26 more
complete returns and three menu-executable handoffs. These cover all seven
objectives, five themes, all three tested mission modes, controls, signed health,
short force/counts, strict spatial and angle limits, time/animation gates,
priority-ordered statistics, overflow, lost objectives, delayed scene completion,
pause/reset and live player/rotation/actor-table replacements at callbacks.

The checker executes the three real actor helpers and SDK sprintf, memset,
direction math and RNG, with state/call ordering, owned records, guards and
returning SP/GP/saved registers compared. Caller-saved registers are clobbered
at supplied boundaries. The RNG seed at 800cbe38 is explicitly owned and its
advance is checked independently against the LCG. Acquisition/free, actor and
world simulation, HUD, rendering/presentation and devices remain supplied.
This establishes loop control-flow behavior under those inputs, not actual
mission resource lifetimes, ordinary play, pixels or full source recovery.

Required check-all passes all thirteen images. Test passes 34 tool tests and
240-file Python lint/format checks. Exact C totals become 893 functions /
450,428 text bytes / 665 units; trial is 320 functions / 129,464 bytes / 227 units,
plus unchanged 638 read-only and 108 assembly bytes. Its partial census is 350
entries: 320 C, one assembly and 29 complete drafts. Matching the loop, recovering
the placement builder, carrying real resource/actor lifetimes through entry,
remaining images/modules, ownership audits and ordinary-play evidence stay open.
Only authored source, tests, symbols, inventory and documentation are committed.


## Trial placement builder and packed patrol decoder

Baseline: local `9552ea7`. Read-only comparison against `../tenchu-decomp` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` used
`src/trial.exe/SetupTrialObjectivePlacements.c` and
`src/trial.exe/SetupTrialMission.c`. These suggest placement/objective roles, but
T1's absolute waypoint expansion and reverse-route construction do not describe
T2's packed command format. No T1 name or field was accepted as identity proof.
Local main actor creation, inventory, resource and pickup sources were consulted
alongside the already reviewed trial AI assignment and route-input bodies.
No sibling repository was modified; no new PC/viewer/research code was imported.

The hash-verified JP trial image establishes three boundaries:

- SetupTrialMissionActors, 8004b768..8004bd3c / 1,492 bytes, frame 80. Direct caller
  80049ae0 is inside RunTrialMission. The complete draft compiles to 1,500 bytes
  with the same frame; address formation, register scheduling and branch layout
  remain different. This body contributes no exact C coverage.
- CreateTrialActorPatrol, 8004bd3c..8004bf4c / 528 bytes, frame 56. Caller 8004bccc
  is the placement builder. The scalar C matches every instruction; a short
  direction temporary preserves the original narrowing/register sequence.
- SetupActorInventory, 8001c440..8001c448 / eight bytes, no frame. Caller 8004bcd8
  is the placement builder. The original body is just return/nop. The following
  entry at 8001c448 is a separate resource routine; the main initializer cannot
  be imported here.

Aligned direct-call and stored-entry scans of trial.exe, trial/datamng.bin,
trial/mapmake.bin and trial/menulay.bin found no additional references to these
three entries. The executable's placement records begin at 800bbd98: twenty
164-byte records with kind/column/row/count in bytes 0..3 and 160 command bytes
at offset four. Cell lookups use the 32-by-32, twelve-byte grid at 800bccb0.
Spawn origin 80077a70 contains four zero words; the pickup table at 8007a19c
contains 1, 8, 7, 9. These remain bindings to retained data, not new source-owned
data coverage. The larger serialized mission record remains incompletely owned.

Player setup always uses placement zero, regardless of kind. X/Z are
column*2000-31000 and 31000-row*2000. Player Y always negates the high height byte
before scaling by 1000. Other actors/pickups use the positive low byte when cell
action has bit 400, otherwise the negative high byte. Facing is derived from
command-zero bits 2..3 plus 2048, retained in position.pad and rotation.vy;
home receives the complete vector. Height is cached before creation, while the
placement coordinates/facing remain live. Pickup kinds 90..93 leave the vector's
fourth stack word untouched and do not create actors or increment enemy count.

The objective nibble is cached before ReadPadPorts. Group 10 and objective-zero
kind ed target null (ed gets health -1); group 60 targets the live player; other
actors target actor one for objectives three/four and the player otherwise.
Motion 700 failure is tested as a signed short, then requests 100, sets state one
and flag two, and equips weapon zero. Group one instead requests motion zero.
Route length, actor kind 11, group, placement parity and cached positive height
choose the thinking code. Actual SetupActorThinking updates the handlers and
returns flags. Objective four kind 10 gets health 50, input disabled and its
second handler cleared; other objectives clear that handler on kind 11. The
remaining-enemy short increments from the cached group after inventory setup.

Patrol allocation requests (count+1)*12 bytes. A count below two clears only the
stored points pointer. Otherwise coordinates are read after allocation and each
iteration clears twelve bytes at scratchpad 1f800000. Commands with bit seven
clear use low bits 0..1 to move one cell (row minus, column plus, row plus, column
minus). Commands with bit seven set retain position, use bits 2..3 for facing
and bits 4..6 for wait. Full x/z/direction/wait records are copied from scratch.
The live count determines both loop extent and sentinel location. Only the
sentinel wait short is set to -1; its other bytes retain allocation contents.
Final actor state is index zero, step one and the allocated pointer. The signed
placement parameter is narrowed before addressing and has no range guard.

check_trial_placements.py links the new draft and exact bodies alongside the
reviewed allocator, mission helpers, direction helper, overlay AI assignment,
route input and full mission draft. Its scalar oracles pass 789 decoder cases,
1,024 placement cases and 36 live mutation/narrowing cases. All command bytes,
all placement input kinds, all objective nibbles, parity, height alternatives,
short motion results, created-kind differences, live globals, partial sentinels,
no-op inventory and owned guards are checked. The allocator is a separately
verified component oracle; newly recovered placement/decoder code never supplies
its own expected results. Caller-saved clobbering and returning ABI are checked.

Four generated routes feed 320 real route-input ticks and actual cleanup. Route
poses are explicitly supplied arrival samples, with waits and reversal carried
between calls; this is not actor simulation or a recorded play route. Fourteen
complete mission runs / 3,167 frames (success and failure for all seven objectives)
execute placement, decoding, AI registration, allocation and freeing from the
actual loop. Each creates/frees three patrol buffers. Actor constructors, motion,
equipment and pickup replies remain supplied, as do earlier resource acquisition,
world simulation, HUD/device and rendering boundaries. Uninitialized pickup pad
words are explicit fixture inputs at the placement entry. No pixels or ordinary
play are established. Prior mission-loop coverage also passes unchanged.

Required check-all passes all thirteen images; test passes 34 tool tests and
241 Python lint/format files. Exact C rises by two functions / 536 text bytes to
895 functions / 450,964 bytes / 667 units. Trial is 322 functions / 130,000 bytes /
229 units, with unchanged read-only/assembly coverage and thirty complete drafts.
Raw preserved spans, readable drafts, byte-matching C and play evidence remain
separate. Only authored source, checks, symbols, inventory and documentation are
committed; generated code/disassembly and proprietary inputs remain ignored.


## Trial actor creation, lazy model loading and motion ownership

Baseline: local `3c5bce9`. `src/game.exe/actor_create.c`, `actor_resources.c`,
`motion_setup.c`, `model_create.c`, `model_dimensions.c`, `actor_collision.c`,
`model_coordinates.c` and the existing constructor/model/file fixtures supplied
reviewed T2 algorithms and record layouts. Read-only T1
`../tenchu-decomp/src/main.exe/HUMAN.C::CreateHumanoid` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8` was checked for conceptual context;
its archive-based constructor and limits are not T2 implementation evidence.
The new sources derive from the JP trial instructions and callers, with no new
PC/viewer/research import and no sibling modifications.

The following complete source boundaries match with the pinned normal flags:

| Entry | Address | Bytes | Frame |
| --- | --- | ---: | ---: |
| LoadMotion | 8001aae8 | 260 | 288 |
| LoadTrialMenuMotion | 8001abec | 236 | 24 |
| SetupMotionRegist | 8001acd8 | 220 | 0 |
| SetupMotionManager | 8001adb4 | 272 | 32 |
| UpdateMotion | 8001aec4 | 748 | 40 |
| OverlayMotion | 8001b1b0 | 460 | 496 |
| CreateActor | 8001bc4c | 2036 | 128 |

The trial motion unit includes a separate menu loader between LoadMotion and
SetupMotionRegist. Its callers in trial/menulay.bin are 800cc65c/800ccb90; that
module also calls registration at 800cc668 and manager setup at
800cc70c/800ccb68. The mission calls LoadMotion at 80049ab4. The constructor
calls manager setup at 8001c348. UpdateMotion has thirteen executable callers
and five menulay callers; OverlayMotion is called at 8001f8f8. Constructor calls
are mission reset 8004b6b8, placement 8004b9e0 and datamng player setup 800cc56c.
LoadTrialActorModel is called only at 8001be60. The executable and all three
trial overlays were scanned; no aligned stored entry pointers were found for
these eight bodies, and mapmake supplies no additional direct callers.

The complete model-loader draft at 8001c448..8001c7c8 emits the original 896 bytes
and 128-byte frame. Nine instructions differ only by s2/s3 allocation in the
final model-load/use/return segment. It remains outside the exact manifest.
The original classification keeps texture coordinates fixed for signed kinds
0..2, 80..82 and f8/f9; f6 is not exempt. A nonnegative TrialActorTextureSlot
loads `%s%s.arc` from `o:\cdimage\game\actor\`, relocates its bundle, performs
actual TIM loading, and for nonexempt kinds copies pixels/CLUTs to the selected
slot relative to slot zero. The slot is reloaded after upload callbacks. The
bundle is freed before loading `%s%s.mdl` from the same directory.

A temporary model establishes MDL relocation and is then freed. Nonexempt kinds
still read its retained header pointer, get the page from the live slot, relocate
palette coordinates using the signed/narrowed arithmetic, preserve texture-page
bits through `page & ~31` before ORing GetTPage's result, and toggle each vertex V
by 128 for odd slots. The slot
then decrements. Negative slots skip TIM acquisition but retain the later table
lookup and decrement. Fixtures own the preceding table row for the minus-one
case; they do not add a production range guard or claim all malformed behavior.

New bindings are established by those loads/stores: ActorDefinitions at 800d8a30
(24-byte records), WeaponDefinitions at 80077b88 (36 bytes), MapActorKinds at
800d94d0, ActiveActorLimit at 80083db4, the descending TrialActorTextureSlot at
80083db8, and six eight-byte ActorTexturePlacements at 8007910c. Main's similarly
placed unknown global is not renamed speculatively. Model/weapon/actor path
bindings occupy 800121c4/800121d0/800121e8/800121f4. MotionLibrary and
CommonMotionRegistry are gp globals 80083ad4/80083ad8; prefixes are 80083adc,
common registrations 800d44d4, and path strings 80012130/80012140/8001215c.
The last is `o:\cdimage\menu\image\demo.mot`. These are retained-data bindings,
not newly owned initialized source data or a complete definition-table census.

The constructor keeps the main table/model/weapon/motion/collision structure,
but loads a missing model and propagates it to definitions with equal names.
Kind 68 no longer mutates definition health. Kinds 11/ed force dimension Y to
1000/1800, then share the player-shape X/Z value 100 and active limit six.
The resulting common height addition remains 200. The original fixed/special
collision branches, signed dimension clamp and divisions remain. Voice lookup
uses the original signed kind; the stored byte value sixteen becomes eight.
The origin is copied before allocation, but home.pad and rotation reload the
caller's pad at separate later points. Readiness still uses kind two or kind
zero with CurrentSequence greater than 93. Registry insertion reloads ActorCount.

CreateActor(-1, position) reads the vector before testing the reset branch,
including the mission's null argument through mapped low RAM. It clears count,
TrackedActor and weapon model caches, restores slot five and returns null.
It does not free or erase actors/models or clear the actor pointer table.
Mission cleanup frees patrols separately and then zeroes LastAllocation; the
next valloc reinitializes the arena to the actual 0x483fe-word free capacity.
Fixtures verify that transition instead of inventing destructor calls.

check_trial_actor_setup.py passes 432 constructor cases, 85 scalar loader cases,
six retained-heap resets, twenty live input/definition/count/slot changes and
27 motion load/release/overlay transitions. Owned synthetic MDL/TIM/motion data
exercise real heap/model construction, coordinate initialization, AI assignment,
motion selection, collision registration and file/bundle relocation. Constructor
scalars, complete records, heap/asset guards, cache aliases, weapon parents,
texture uploads/face fields, ABI and callback order agree across original,
rebuilt and independently linked C. Overlay inputs have distinct key pointers,
so masked restoration and the unchanged final-bone bug are observable.

Fourteen complete RunTrialMission cases / 3,167 frames execute the existing
LoadMissionActors draft and all four actual constructors (56 creations), followed
by actual placement and patrol cleanup. All seven objectives have success and
failure cases. Three patrol buffers per mission are released while actors remain
allocated, then fourteen actual valloc calls verify arena reclamation. The player
initializer's existing stack difference is normalized only for the contents of
its vector and downstream path/RECT arguments; printf traces include only the
arguments selected by each known format. Other addresses, state and ordering
remain compared. The existing initializer remains nonmatching and is not counted
again as newly recovered C.

FindDiscFile/PollFileRead replies, GPU transport/synchronization and terminal
equipment are supplied. LoadFile/LoadDiscFile/BeginFileRead and real allocation
execute; modeled disc replies do not establish device timing. The mission keeps
its supplied terrain resources, world simulation, pickups, HUD and presentation.
These owned instruction checks establish neither ordinary play nor pixels or
complete resource ownership. The earlier placement and mission checks continue
to pass after allowing the placement machine to execute constructor/motion calls.

Required check-all passes all thirteen images. Test passes 34 tool tests and
242-file Python lint/format checks. Exact C increases by seven functions / 4,232
bytes to 902 functions / 455,196 text bytes / 669 units. Trial is 329 functions /
134,232 text bytes / 231 units, plus unchanged 638 read-only and 108 assembly
bytes; its partial census is 361 entries with 31 complete drafts. Only authored
source, checks, symbols, inventory and documentation are committed.


## Trial mission theme, mesh and collision ownership

This increment begins from local revision `b2ec81c`. It reuses the reviewed
sources and authored fixtures in `tools/check_trial_actor_setup.py`,
`tools/check_trial_map_resources.py`, `tools/check_trial_terrain_mesh.py`,
`tools/check_trial_collision_build.py`, `tools/check_trial_terrain_visibility.py`
and `tools/check_model_vertices.py`. Their original game/engine and sibling
provenance is recorded in the preceding sections. No additional code or
knowledge is imported from sibling repositories in this increment.

Verified JP trial.exe bytes identify InitMapEffects at 8002f42c..8002f434 and
ClearMapEffects at 8002f43c..8002f444. Both consist of jr ra / nop. The complete
RunTrialMission caller supplies the map at 80049aa4 during setup and at 8004b698
during cleanup. The matching main-game implementations at
`src/game.exe/map_effect_init.c` and `map_effect_clear.c` were inspected to
identify the trial omission of weather setup/clearing, not copied as T2 proof.
A word-aligned direct-jal and pointer scan of the verified trial.exe,
trial/datamng.bin, trial/menulay.bin and trial/mapmake.bin images finds only those
two call sites. The intervening empty entry at 8002f434 has no such references
in this set and keeps its unresolved identity. Two independent eight-byte C
units own only the caller-supported bodies.

`tools/check_trial_mission_resources.py` composes real theme/CAB/file wrappers,
map decoding and lighting, generated terrain meshes, object placement and
collision publication with the recovered actor/motion/mission pipeline. It uses
the existing synthetic archive/model/image/motion generators. Theme CABs exercise
actual metadata and TIM lookup; mission CABs hold weapon textures and motion.
Theme three additionally packs both actor MDL/TIM pairs, while theme zero loads
those files individually. Supplied disc replies fill the actual read buffer and
DiscFile.size. Packed assets must not appear in the disc-acquisition trace.

Four full theme-to-mission lifetimes / 822 frames execute sixty-four generated
chunks, sixteen actor constructions and four real mission cleanup/arena-reset
sequences. Each published map retains all 1,025 allocated nodes across sixteen
cells. One static object, one dynamic object and two action records exercise
real placement allocations. At mission entry, 42 allocations are checked live:
six source models, sixteen chunk models, sixteen generated headers, two model
archives, the lighting workspace and the collision-node buffer. All are checked
freed at the ResetEffectSystem boundary. The three object arrays remain live;
the original map cleanup does not call FreeMapObjects, and both trial map-effect
hooks are empty. Actor records and model state retain their prior ownership
rules. The published CurrentTerrain/cell pointers remain stored even after the
node buffer is released. A following actual valloc restores the retail
0x483fe-word arena and reuses its first allocation.

DrawTrialTerrain, UpdateTrialTerrainVisibility and IsTrialTerrainOnScreen also
execute through the complete loop. The existing projected_triangles helper
supplies only RTPT results; actual COP2 transport, view-matrix loading, distance
selection, screen tests and terrain submission decisions run. Original,
byte-exact rebuilt and 61 independently linked source units agree on owned
memory, callback sequence/arguments, texture uploads, file/equipment events,
projection inputs, GTE control registers, returns and ABI. Existing stack-frame
differences are normalized only for reviewed stack-vector/path/RECT arguments,
temporary face-array contents, local height-output addresses and stack-clearing
destinations. Final owned state still compares all generated mesh/node contents.

The independently linked pack includes the existing complete nonmatching model,
player initializer, placement, mission, theme/decoder/file-pack, mesh/lighting,
node, footprint and object-placement drafts. These checks do not promote any
of them to exact C coverage. Shared actor mission-state construction and source
selection are reused without changing their prior fixture behavior. Heap-chain
traversal now permits an explicit larger bound for these combined lifetimes;
the existing default remains 64 blocks.

Disc acquisition, GPU transport, projection results, module-loading replies,
terminal equipment, pickups, world simulation, final object/model drawing,
effects/items, HUD, sound and device/presentation calls remain supplied as
documented by the fixture. These are synthetic CPU ownership/visibility checks,
not ordinary play, real disc timing, pixel verification or complete resource
ownership for the remaining boundaries. The required thirteen-image check-all,
34 tool tests, 243-file Python checks and 32 allocator instruction cases pass.
The actor companion's prior 432/85/6/20/27 case counts and fourteen complete
missions / 3,167 frames also pass after extracting shared mission state/source
selection. No previous evidence count is increased by this refactor.
Only the two empty map-effect functions add exact coverage: sixteen bytes,
bringing totals to 904 functions / 455,212 bytes / 671 units. Trial is now
331 exact C / 134,248 bytes / 233 units, with unchanged 638 read-only bytes,
108 assembly bytes and 31 complete drafts.


## GAME weapon definitions and model identifiers

This increment begins from local revision `b82c51e`. The verified JP images are
GAME.EXE SHA-256
`3bbc636c1d18dba2827b61dab84ae247218d7073eab7482ce382d15402dd829b`
and TRIAL.EXE SHA-256
`68f4ae7fcda79557719e4067f51918a2759e4976039bec6e5012d346ab957a7e`.
The existing WeaponDefinition layout in include/actor.h is checked against
src/game.exe/actor_create.c, actor_equipment.c, actor_frame.c,
actor_transitions.c and model_part_collision.c. Their prior sibling provenance
is recorded above. No additional sibling code or knowledge is imported here.

CreateActor at 8001b5ac finds a matching kind, iterates consecutive records,
loads named models lazily, attaches each to its selected body part and stores
the instance in the designated weapon slot. Its reset path clears cached model
headers until kind -1. EquipCurrentActorWeapon at 8001f768 uses the same group
boundary, part, center and radius fields; the draw path consumes the two trail
endpoints. These consumers establish the 36-byte record interpretation and
table boundary, rather than a guessed resource count or T1 debug name.

src/game.exe/weapon_data.c owns 153 records at 80081e5c..800833e0, including the
final sentinel. The 152 active records contain 58 distinct consecutive groups,
including the initial empty 0xff group. Every reserved halfword and model cache
initializer is zero. src/game.exe/weapon_model_names.c and
include/weapon_models.h name all 98 distinct string objects without translating
their original identifiers. Ordinary C arrays reproduce 69 data bytes at
800121b8..800121fd and 721 small-data bytes at 8008e500..8008e7d1. Each span's
following three alignment bytes remain unowned; there are no padding objects
or embedded model assets. Strong C definitions replace the corresponding
retail-address linker symbols in whole-image linkage.

The corresponding TRIAL table at 80077b88..8007910c also has 153 records and
98 names. Resolving name pointers before comparison leaves every scalar and
string identity equal to GAME. This supports later reuse, but neither trial
data ownership nor trial initialized-data fixture support is claimed here.

tools/check_actor_equipment.py retains its original equipment/contact/swap
fixtures and adds all 58 actual groups. Each runs mode 0, then 2, then 1 through
the real equipment, model-part collision and swap code. A third machine uses
the rebuilt consumers with both new C data units independently linked into
the source arena, including relocated name pointers. Scalar expectations
verify all 174 steps per implementation, including first-slot retention and
last-record geometry when a group repeats a body part. Every table scalar and
name identity is compared, as are complete owned actor/model/contact states,
guards, current-actor context and callback traces. Equipment leaves all table
and string bytes intact. The fixture supplies synthetic models and actor
records; it does not exercise actual MDL loading or ordinary play.

All thirteen rebuilt images remain exact. The required 34 tool tests and
243-file Python formatting/lint checks pass. The equipment companion retains
192 equip/context, 240 contact/trail and 144 swap/voice cases; actor setup
retains 94 bone-dimension, three cache-reset and 36 complete-actor cases.
These two data-only units add 6,298 initialized bytes: 5,508 table bytes and
790 string/alignment bytes. Five data-only units now own 6,862 initialized
bytes, with text/function, read-only and handwritten-assembly totals unchanged.


## Campaign actor, motion registration and mission-cast data

This increment begins at local revision `77028e7`. It uses the verified JP
game/datamng.bin SHA-256
`e4c5075b7757c1649077c159bcae06f8c22935a23720c967a273511a021e281b`
and the previously recorded GAME.EXE identity. Read-only PC revision
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
`crates/tenchu-assets/src/tenchu2/registry.rs`, supplies the existing table-layout
and cast interpretation lead. Original module bytes and the already recovered
T2 consumers determine extents, aliases, signed fields and writable caches.
No Rust implementation or game resource file is imported.

The main-image consumers inspected are src/game.exe/actor_resources.c,
actor_create.c, actor_placement_menu.c, mission.c, motion_setup.c and motion.c.
ActorDefinitions is searched in 24-byte steps; resource loading shares cached
headers by model-name comparison, while creation uses the exact weapon,
turn/sight/skill/health and registry fields. Mission setup can replace model-name
pointers and gameplay values, so these definitions remain mutable.
SetupMotionRegist at 8001a638 scans eight-byte rows until a negative action,
resolves clip IDs through MotionLibrary and fills the pointer field.
UpdateMotion at 8001a824 searches the selected actor registry before the common
fallback. LoadMotion establishes the common registry at 800d2f68. Cast traversal
uses 24 maps, three character choices and sixteen signed-short slots, stopping
at the first -1 in each list.

src/game/datamng.bin/actor_definitions.c owns 3,144 bytes at
800d74e4..800d812c, with 130 active definitions and one sentinel.
actor_model_names.c owns 657 bytes at 800d0610..800d08a1 for all 78 referenced
model names. Original spelling, distinct string objects and shared pointers are
preserved; the next three alignment bytes stay raw. actor_casts.c owns 2,304
bytes at 800d82ac..800d8bac, including all 72 lists / 252 active references and
their zero-initialized tails. include/actor_registry.h declares the model-name
and registry symbols; the existing ActorDefinition/MotionRegistry types are used
without layout changes.

The sixteen actor_motion_*.c files own all 86 registries reached from these
definitions or the common-registry global. There are 2,063 records / 16,504
bytes: 1,977 action-to-clip mappings and 86 exact {-1, -1, 0} sentinels.
All initial clip caches are zero. The original model identifier and first actor
kind distinguish names when one model uses several different registries. The
single action-0/clip-637 table is shared by thirteen actors; the Seki registry
contains only its sentinel and therefore uses common fallback for selection.
Every shared registry remains one C object rather than duplicated initializers.

The owned extents span 800d2f68..800d7150 with deliberate gaps: fifteen extra
terminator records and two other motion-shaped lists at 800d6998..800d6a18 and
800d6b10..800d6b88. These are not reached from the reviewed actor/common pointers;
their full reference/identity audit remains open, and their bytes stay raw.
Contiguous groups use separate source units so no synthetic padding or guessed
extra array extent is needed. config/units.json records all nineteen data spans.

tools/check_actor_registry.py checks actor fields, all model names, distinct and
shared pointer identities, casts, weapon-kind references and every registry
against the original. All nineteen C data sources are also linked together in
the separate source arena; a fixture-only accessor returns the relocated actor,
common-registry and cast addresses. Every nested name/registry pointer must lie
in that arena, and scalar comparisons retain the original object-sharing graph.

The real SetupMotionRegist resolves all 1,210 distinct clip IDs in an authored
library and later replaces those caches with pointers into a second library
location. Every registration row and sentinel is checked after both passes.
Real UpdateMotion executes all first-pass registered actions plus common
fallback and absent-action cases, followed by a second pass after rebinding.
The shared scalar selection expectations check clamping, blend/count state,
cached motion/key pointers, tangent fields and wrapped model rotations. Original,
rebuilt and independently relocated data agree on 2,404 selections and 2,560
carried PlayMotion frames, complete guarded model/manager/control state,
publication traces and returning ABI. Supplied library/clip bytes and unrelated
module/source bytes must remain unchanged. Only the manager's registry pointer
is normalized in cross-implementation playback snapshots; its full value is
checked separately at each selection.

Existing check_motion.py COP2 arithmetic and matrix-publication transport are
reused, with clip_data/selected_state from check_motion_setup.py. The latter now
accepts an explicit clip address; MotionMachine accepts an explicit instruction
budget for the longer library searches. Prior defaults are unchanged. These
are synthetic instruction fixtures, not actual animation/model assets, full
mission resource loading, rendered pixels or ordinary-play evidence.

For the unrelated equipment-selector review, read-only T1 revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
`src/main.exe/BriefingAndInventorySelectionScreen.c`, remains comparison context
only. Ordinary casts, conditional stores and a byte local do not close the
already documented 240/-16 load difference. No selector source or SDK type is
changed and no new function match is claimed.

Required check-all passes all thirteen exact images. Test passes 34 tool tests
and 244-file Python formatting/lint. Existing motion checks retain their
152/4/8/6 setup and 152/110/176 evaluator/tangent/playback counts; actor-resource
and setup checks retain 120 and 94/3/36 cases, respectively. Module inventory
retains seven reviewed boundaries, zero gaps/conflicts, 38 unresolved call
targets and 17 data-pointer targets. These nineteen data-only units add 22,609
initialized bytes without increasing exact function or text coverage.


## Stealth event programs, weapon frames and loot definitions

This increment begins from local revision `099023d`, using the recorded JP
GAME.EXE and game/datamng.bin identities. Read-only PC revision
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
`crates/tenchu-assets/src/tenchu2/registry/stealth.rs`, supplies the existing cue
interpretation lead. The earlier registry.rs and loot.rs provenance above also
applies. The JP consumers in src/game.exe/actor_death.c, actor_transitions.c,
actor_inventory.c, actor_equipment.c and mission.c determine parameter decoding,
lookup order, state changes and map-twelve pointer replacement. No T1 identity,
Rust code or external asset is substituted for these instructions.

src/game/datamng.bin/stealth_events.c owns 800d7150..800d7484 / 820 bytes. There
are twenty ordinary event arrays and one map-twelve array, totaling 184 four-byte
records including 21 {-1, 0, 0} markers. The final 84 bytes contain three rows
of seven pointers in drawing/falling/crouching/front/back/right/left order.
Tatsumaru drawing and back share the array at 800d7348; the map-twelve array is
at 800d741c. Mission setup replaces all seven Tatsumaru pointers with that array.
Ordinary typed arrays and named references preserve both sharing and record order.

include/actor_control.h names the four implemented effects and five controls.
The existing ControlCurrentActorDeath switch uses those constants with no
instruction changes. Victim voice, blood, attacker voice/sound, weapon hold/
release, root freezing, finish and victim focus follow the JP call/store order.
Blood parameters retain their part index and quarter-turn bits; attacker cue
values twelve and above remain sound identifiers, not actor voice numbers.
The original effect-3/default skip behavior is unchanged.

src/game/datamng.bin/weapon_motion_frames.c owns 800d7484..800d74e0 / 92 bytes:
22 clip/frame overrides and a {-1, 0} sentinel. ControlCurrentActorTransitions
at 80028704 searches this table for both drawing and sheathing, falling back to
signed duration/3 only when absent. The following four-byte AttackDefinitions
pointer remains outside owned data. src/game/datamng.bin/loot_definitions.c owns
800d812c..800d82ac / 384 bytes, with 47 actor rows and their sentinel.
src/game.exe/actor_loot_items.c owns the six destination bytes at
8008e7e0..8008e7e6, leaving the following two alignment bytes raw. The original
unsigned-byte fields are retained: negative initializers encode fixed quantities
through wrapping, while positive amounts use rand() modulo (2*amount + 1).
SetupActorInventory at 8001bcd4 still clears 21 bytes and performs the kind-group
0x20/0x30 random-item draw before looking up its six configured loot columns.

tools/check_actor_death.py now loads the exact original/rebuilt data module
and carries all 21 character/style selections plus seven map-twelve overrides
through dispatch and cleanup. Scalar cue expectations and complete guarded
actor/player/context/collision state agree across 3,359 event frames / 196 cues.
Callback traces include blood part/yaw, audio/rumble, temporary player context,
root freeze, focus and collision teardown. Animation counts and completion are
supplied; posed world points, audio/effects, weapon changes and collision setup
retain the existing explicit fixture boundaries. No actual animation/resource
acquisition, pixels or ordinary-play result is claimed.

The 84 additional skip/marker checks preserve two concrete edge behaviors.
Missing an event's exact frame leaves its cursor unchanged, even on a later
frame beyond the final cue. When the cursor is at {-1, 0, 0} and motion count is
-1, the controller calls victim voice zero and increments beyond the marker;
there is no terminal-frame guard. Original/rebuilt data and the humanised switch
retain this behavior. The checker extracts shared snapshot and effect expectation
helpers without changing the previous comparisons or callback boundaries.

tools/check_actor_transitions.py adds 276 cases covering each actual timing
override and an absent-clip fallback, with adjacent frame counts, draw/sheathe
state and named/unnamed weapons. tools/check_actor_helpers.py adds 1,024 cases
over every byte-sized actor kind and four seeds. Its shared scalar loot model
checks the initial class draw, fixed/random amounts, exact RNG advancement,
the 21-byte inventory clear and all surrounding bytes. Data tables must remain
unchanged. These two checkers retain their existing supplied equipment, voice,
terrain and presentation boundaries.

The existing private JP records remain read-only under
`../tenchu-shinobi-gaisen-pc/private/tenchu2-campaign-20261108/`:
`jp-death-oracle.jsonl`, `jp-special-oracle.jsonl` and `jp-loot-oracle.jsonl` retain
their previous 27,600 / 23,000 / 13,000 passing totals. The missing historical
/tmp volume cache was replaced locally with ignored `.build/disc/volume.dat`,
read from the existing `.build/disc/source.bin` via tools/disc.py. GAME.EXE and
game/datamng.bin were hash-checked before extraction. The 176,523,264-byte volume
has SHA-256 `e7101bc7aedf9369981626fcd4c08c709a66350329da9cea55ced3002e45c770`;
its metadata remains ignored at .build/disc/volume.json. This reuses the saved
instruction workflow and does not create or claim an ordinary-play capture.

All thirteen images remain exact; the required 34 tool tests and 244-file Python
formatting/lint pass. Prior owned death cases retain 216/177/200/560/171/8;
transitions retain 437/180/340/307/121; helpers retain 80/265/7/9/45.
The four data-only units add 1,302 initialized bytes. Exact text/function,
read-only and handwritten-assembly coverage is unchanged; the named death
controls are a humanisation of an already matching function.

## Exact nested story texture archive upload

Starting from `db06e7e`, the recorded JP game/event.bin identity supplies the
608-byte UploadStoryTextureArchive body at 800d5874..800d5ad4. Existing event
resource provenance above remains applicable. The four remaining instructions
match when each source-relative pixel/CLUT coordinate precedes addition of its
destination-region origin in scalar C. Signed halfword inputs keep these
intermediates within 32-bit range; the stores, register choices, branches and
helper calls all match the original. No compiler profile, SDK declaration,
register constraint or inline assembly changes were used.

src/game/event.bin/story_texture_upload.c now owns that text span. The existing
independent resource fixture selects it from src rather than nonmatching and
retains 220 archive, 288 character/object, 73 file/sprite, 108 clothing and
30 live-boundary cases plus twelve carried calls. Original, rebuilt and separately
linked C agree on guarded buffers, heap state, uploaded data, return values,
callback order and ABI. Files and GPU upload/sync remain supplied leaves; this
adds no actual device, rendered-scene or ordinary-play evidence.

Read-only PC revision c3bbf1f12635002f6675aaee298b5d48813cbf2e was rechecked.
Its private/tenchu2-campaign-20261108/jp-event/c/800d5e80.c and
jp-controllers/c/8002ba28.c were consulted for neighboring object-loader and
hurt-controller lifetime/comparison leads. Their ordinary C variants did not
match; no exported decompiler output or variant was imported. The existing
T1 revision 78c1d9725eb5bd7da87b974ab87a3395f36619d8 was also rechecked; no new
T1 identity or implementation transfer is claimed.

All thirteen images, 34 tool tests and 244-file Python lint/format checks pass.
The event inventory has 39 reviewed entries with no gaps or conflicting extents;
86 external call and 46 data-pointer targets remain unresolved by that census.
This adds one matching C function / 608 text bytes; data, handwritten assembly
and runtime/ordinary-play coverage remain separate and unchanged.


## Trial map-building overlay helpers

Starting from local revision `979c4b8`, the authoritative image is the existing
hash-verified JP trial/mapmake.bin, SHA-256
`6ecf1f646eae7d4daf1d4a2405f12f0193636f6eae12fa750b264198bda71528`,
loaded at 800cc2c8 with inherited trial GP 80083a44. TRIAL.EXE calls the loader
at 80045508/80045578 and enters the overlay at 800cd290 from 80045518. Its path
pointer is 80012b78; the existing loader uses the module load-slot word at
80012804. The reviewed code interval 800cc3bc..800d4038 has no GP-relative
accesses and calls SDK routines in TRIAL.EXE. The image's -G0 setting follows
these instructions, not a per-function matching exception.

The new reference/trial-mapmake-functions.tsv records eight complete boundaries
and their T2 callers. src/trial/mapmake.bin owns packing at 800cc3bc / 96 bytes,
actor-kind lookup at 800cc41c / 128, terrain application at 800d3b64 / 76,
variant cycling at 800d3bb0 / 420, cursor conversion at 800d3d54 / 84,
Y/X vector rotation at 800d3da8 and 800d3e7c / 212 each, and packed patrol
traversal at 800d3f50 / 232. Descriptive names follow T2 data/call behavior;
no debug identity is claimed. No direct call or aligned pointer to the cursor
leaf was found in TRIAL.EXE or this overlay. The camera helper at 800d3a44 calls
the X and Y rotations at 800d3aa8/800d3ab8. Patrol-editor callers are 800d24e4
and 800d28f0. Existing trial_map.h layouts and trial_ai.h mission-header ownership
supply the verified shared types; no decompiler output is imported.

Read-only comparison sources are:

- `../tenchu-decomp`, revision
  `78c1d9725eb5bd7da87b974ab87a3395f36619d8`: src/trial.exe/mission_editor.h,
  terrain_geometry.h, IsTrialPatrolStepBlocked.c, EditTrialPatrols.c and
  SetupTrialMission.c provide editor/route context. T1's four-byte route records
  differ from T2's packed bytes. The matrix-based rotation in src/trial.exe/EFFECT.C is not
  identified as either T2 axis helper. No T1 implementation is transferred.
- `../tenchu-shinobi-gaisen-pc`, revision
  `c3bbf1f12635002f6675aaee298b5d48813cbf2e`:
  crates/tenchu-assets/src/tenchu2/layout.rs provides campaign-route context;
  that representation is distinct from this trial packed route and is not imported.
- `../tenchu-decomp-glitch-research`, revision
  `05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`: file inventory only; no new code
  or identity evidence is taken from it.
- `../tenchu-viewer`, revision
  `677cdc1f37710eec17b0479e7714dc3be09f2003`: README.md patrol context and
  BIZHAWK.md capture/replay workflow remain reference material. This increment
  adds no capture or ordinary-play claim.

The C preserves unmasked packed indices, missing-kind return one, byte index
wrap, unchecked terrain groups/counts, group-mode-one reversal/gate bypass,
aliased read/write order, signed coordinate narrowing and fixed-point overflow.
Both rotations copy an uninitialized VECTOR pad from their stack temporary.
Nonpositive patrol steps leave facing in the incoming T4 register; positive
steps decode wait bit seven and heading bits two/three, otherwise moving by
bits zero/one. Neither route_count nor a 160-step bound is checked by this leaf.

New tools/check_trial_editor.py runs the original image, exact rebuild and all
eight C units linked into the separate source arena. Scalar expectations compare
entire owned buffers/guards and returning ABI. It passes eight maps / 8,192 cells,
4,683 kind lookups, 32 applications, 1,536 cycles, 96 cursor cases, 384 rotations,
416 patrol cases and 48 carried edit/pack calls. Actual sine/cosine and the nested
terrain-application body execute. Seeded stack/T4 values verify the untouched
results instead of assuming zero; inputs include aliasing, narrowing, overflow,
invalid counts and all 256 patrol command bytes. The full module must remain
unchanged. These helpers require no supplied device callbacks, but their tests
do not execute editor resource acquisition, rendering or the interactive loop.

All thirteen image comparisons, 34 tool tests and 245-file Python lint/format
checks pass. The provisional inventory reports 42 entries / eight reviewed,
zero extent conflicts/gaps, 54 external call targets and no data-pointer targets
without entries. This is not a completed census. This increment adds eight
exact C functions / 1,460 bytes / eight units; source data, handwritten assembly
and ordinary-play coverage are unchanged. Generated analysis and all game bytes
remain in ignored directories.


## Editor patrol validation and camera/input orientation

This increment begins from `3bbc1cd` and uses the same hash-verified JP mapmake
image recorded above. Three bodies now match under the existing -G0 profile:
ValidateTrialPatrols 800ce234..800ce35c, UpdateTrialEditorView 800d3a44..800d3b20,
and RemapTrialEditorInput 800d3b20..800d3b64. The complete CanTrialPatrolStep
800ce35c..800ce7c0 remains a 1,124-byte nonmatching draft. New sources are in
src/trial/mapmake.bin and nonmatching/trial/mapmake.bin; the reference TSV records
all four complete boundaries and their T2 callers.

The validation callers are 800cd48c, 800cd664, 800cd6b0 and 800d1618. Its actual
predicate call is 800ce2b4; interactive patrol editing calls the same predicate
at 800d2b88/800d2bfc/800d2c80/800d2d04. The latter caller checks each map edge
before calling; validation does not. Both return polarity and arguments differ
from the T1 IsTrialPatrolStepBlocked lead. Read-only T1 revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, src/trial.exe/IsTrialPatrolStepBlocked.c
and mission_editor.h, supplied terrain/route context only. No T1 body is copied.
The previously recorded PC, glitch-research and viewer provenance remains context;
this increment introduces no further imports or captures from those repositories.

The predicate reads the two TrialMapCell height high bytes, destination action
bits 0x800/0x4c8 and class 0x5000, then the destination object's low flags/class
0x9000 before checking ramp bits two/four and rotations. It does not reject
occupied placement slots itself. Equal-height ramp-to-flat travel accepts every
direction; several ramp-to-ramp paths require matching or opposite orientations.
The column/row/direction arguments narrow to signed short, while neighboring
indices are computed after promotion. Counts, positions, object indices and
rotations remain unchecked; no symmetrical-path or range correction is added.

Validation consumes TrialMapPlacements slots 1..19 and commands 1..route_count-1,
retaining live count loads and all route bytes after a truncated count. Decoding
movement inside the non-wait branch matches the original register/scheduling
choices. The camera body reads eye 800bcc10, target 800bcc20 and pitch/yaw at
80084308, rotates eye-minus-target about X then Y, reloads the target and writes
CameraReferenceView at 80089d80 before GsSetRefView2 at 80066360. The six coordinate
stores leave the other view fields untouched. The enclosing camera controller
at 800d3640 updates orientation 80083e8c modulo four alongside quarter-turn yaw
changes, supporting the new descriptive global names. Camera callers include
800d2590/800d289c/800d299c/800d39b0.

Input-loop calls 800cd3a0/800cd418 establish the input remapper. Its data at
800d4070 consists of four fifteen-halfword rows, with 1/2/4/8 cardinal values
permuted by view orientation. It retains bits 0xff0f and replaces bits four
through seven from the shifted table value. The unchecked nibble can equal
fifteen and read the next row or following data. Table bytes are still raw
coverage; no padded sixteen-entry replacement is introduced.

New tools/check_trial_editor_navigation.py reuses the guarded trial machine and
separate source arena. All eleven exact units and the full predicate draft run
independently together. Scalar acceptance rules cover 7,737 cases: every pair
of ramp masks/cardinal orientations over seven relative heights, destination
obstacles and object flags, invalid rotations/directions and adjacent storage
at map edges. Ninety-six validation passes execute 34,195 actual predicate
calls, comparing their order, coordinates, full placements/route storage and
ABI, with counts 0/1/2/10/160/255 and a second pass over retained results.
The 640 remapping cases include all sixteen direction nibbles, signed/out-of-range
orientations and argument narrowing. Eighty camera cases cover fixed-point
wrapping and signed angle limits through real rotation/trigonometry instructions;
the full 32-byte SDK view payload is checked, with publication supplied. All
module bytes remain unchanged. These tests establish no GPU output, interactive
editor loop or ordinary-play evidence.

The three exact functions add 584 text bytes / three units. The predicate remains
outside matching coverage despite its behavior checks and equal compiled length.
All thirteen exact images, 34 tool tests and 246-file Python lint/format checks
pass, as do the earlier editor-helper regressions. Inventory has twelve reviewed
of 42 provisional entries, no gaps/conflicts, 54 external call targets and no
data-pointer targets without entries. Source data, assembly and ordinary-play
coverage remain unchanged.


## Complete mapmake camera and cursor controls

Starting from local `bf3c43d`, the recorded JP mapmake image supplies
MoveTrialEditorCursor 800d3240..800d3640 / 1,024 bytes and
ControlTrialEditorCamera 800d3640..800d3a44 / 1,028 bytes. Both match under the
unchanged -G0 module profile. The tool dispatcher calls them at 800d1590 and
800d1518 respectively; it supplies one to the camera's only_when_moving argument.
The cursor path is skipped while the camera modifier is held or the tool-state
flag at 800d41be is nonzero. Those surrounding dispatcher bodies remain
unrecovered; their calls establish these boundaries and parameter interpretation.

The input loop at 800cd374..800cd3cc and its second path beginning 800cd3ec
establish raw current/pressed words at 800d41b0/b2, remapped held/current/pressed
words at 800d41b4/b6/b8 and the cursor-moved result at 800d41ba. Held means the
intersection of previous and current remapped input, not a copy of current input.
The repeat counter is 800d4058; tool mode 800d405c selects terrain/actors/patrols
in the dispatcher. Terrain-view mode 800d405e is also passed to
PrepareTrialTerrainFaces at 800cea6c and read by drawing at 800cebd8/800cf044.
The cell-edit latch at 800d4060 is set by terrain editing at 800d1e48 and cleared
on movement. The names follow these consumers; no T2 debug identity is claimed.

Camera state consists of pitch/yaw/coupled-yaw steps at 800842f4/f6/f8 and
zoom step/current/target, pitch target and yaw target at
80084318/1a/1c/1e/20. Initialization at 800cc820..800cc888 confirms the existing
SVECTOR rotation layout, pitch 1000, zero Y/Z and cleared steps/targets. The
camera retains full-word chord comparisons, signed remainder for terrain-view
cycling, existing clamp calls at 8002ec28, modulo-4096 rotations and short zoom
wrapping. Reset multiplies the signed direction by 1024 before subtracting;
this scalar form matches the original single load. The alternative shift form
used a redundant load and compiled eight bytes short. No variant is imported as
an instruction patch or per-function compiler exception.

Read-only T1 revision `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
src/trial.exe/EditTrialTerrain.c, DrawTrialEditorTerrain.c and mission_editor.h,
was checked for camera/input context. T1 uses a different editor/view arrangement;
no body or layout was transferred. The earlier PC, glitch-research and viewer
provenance remains applicable background, with no new code import or capture.

src/trial/mapmake.bin/camera_control.c and cursor_move.c own the complete bodies.
Readable names describe the state roles and direction enum; comments retain the
coupled-yaw gate omission, equality-only stopping and patrol-mode repeat behavior.
Cursor and camera stores remain byte-exact despite grouping related movement
assignments in C. Invalid coordinates pass unless equal to the tested edge,
extra pressed bits fail equality tests, repeated-input counters wrap, and the
camera advances before testing stop conditions after view publication.

New tools/check_trial_editor_camera.py compares original, exact rebuilt and all
thirteen independently linked C units. Owned memory includes the complete module,
so only scalar-expected changes to module state are permitted, alongside guarded
main-image globals and view records. All 407 camera and 2,736 cursor cases pass,
covering chord rejection, signed extrema, clamp limits, step gating, repeat
thresholds/parity, mode two, diagonal inputs, edge equality and arithmetic wrap.
Four supplied sound/view mutations test live reloads, including changed input,
mode, moved state and completion targets. Actual ClampInt, both rotations and
SDK sine/cosine execute; sound and GsSetRefView2 remain supplied boundaries.

Carried sequences pass 385 calls / 313 ordered clamp, sound and full-view events:
quarter turns, full pitch/zoom travel and limits, yaw reset, held-repeat input,
map-edge stops, patrol-mode transitions and release. A separately seeded pitch
of 110 decremented toward 100 retains its -75 step over 64 calls; equality-only
completion does not snap after overshooting. The test checks the original ongoing
motion without asserting a general termination bound. This is not an ordinary
editor capture, rendered-view proof or completion of the interactive loop.

The increment adds two matching C functions / 2,052 text bytes / two units.
The module's final 3,576-byte text interval is now entirely owned by exact C.
The complete terrain-step draft stays outside matching coverage; source data,
handwritten assembly and ordinary-play coverage remain unchanged.

All thirteen image comparisons, 34 tool tests and 247-file Python formatting/
lint checks pass. The navigation regression retains 7,737 step cases, 96
validation passes / 34,195 calls, 640 remappings and 80 view updates. The
provisional module inventory has fourteen reviewed of 42 entries, no gaps or
extent conflicts, 54 external call targets and no data-pointer targets without
entries. The remaining 28 proposed bodies still need review.


## Mapmake tool dispatch, placement lookup and actor editing

Starting from local `f401481`, the pinned JP trial/mapmake.bin image, SHA-256
6ecf1f646eae7d4daf1d4a2405f12f0193636f6eae12fa750b264198bda71528,
supplies ControlTrialEditorTools 800d1500..800d163c / 316 bytes and
FindFreeTrialPlacement 800ce1ac..800ce1ec / 64 bytes. Both complete C bodies
match under the unchanged -G0 module profile. The dispatcher caller at 800cdde8
passes the working cell selected by signed cursor row/column. Its calls at
800d154c/800d1564/800d1574 distinguish terrain, actor and patrol tools. The free
lookup caller at 800d21a4 consumes its signed short result, while the preceding
kind lookup call at 800d20e4 supplies the selected actor kind byte.

The complete FindTrialPlacementKind draft owns the reviewed 800ce1ec..800ce234
boundary as source evidence, not matching coverage. It compiles to 64 of the
original 72 bytes: the first 56 bytes agree and only the failure-return tail
differs. Direct-return, assignment, break, while/do, local-type and shared-return
variants remain ignored analysis artifacts. No candidate is counted as a whole
matching body or imported as a byte patch.

EditTrialActors is the complete reviewed 800d1fc8..800d276c / 1,956-byte boundary.
Its draft compiles to 1,932 bytes, retaining a 40-byte frame versus retail's
64-byte frame and further branch/register/address-scheduling differences. The
source recovers placement and unique-kind relocation, terrain/object gates,
mission-dependent deletion, first-command facing, route-entry camera shifts,
preview reset and the palette's repeat/scroll state. The code lives under
nonmatching/trial/mapmake.bin and is executed independently; it adds no exact C.

T2's 800bab18 retained mission record supplies the already-reviewed header at
offset zero, the packed map at +280 (800bad98) and twenty 164-byte placements at
+1280 (800bbd98). TrialEditorMission describes those verified regions while
keeping +20c..+280 and +a80..+1280 opaque. This is data-layout evidence, not
unexplained compiler-frame storage or a new initialized-data ownership claim.
The lookup bodies and the actor editor's direct +1280 loads verify the enclosing
record base. Existing TrialPackedMap/TrialMapPlacements symbols remain aliases.

The actor-choice builder at 800cc49c initializes two-byte kind/thumbnail entries
at 800d41f0 and publishes their short count at 800d41ee. Rendering at
800cff0c..800d0024 corroborates the signed selected index at 800d4068, the
selected column in a five-thumbnail horizontal strip at 800d406a, and the second
entry byte's sprite-pointer indexing. The strip places sprites at X=-63+40*i,
Y=83, and its cursor uses the same column scale. These consumers correct the
initial row interpretation; all committed names use ActorChoiceColumn.
The shared choice-repeat counter is 800d405a. Patrol selection/facing are
800d4066/800d41c4. The preview's step/direction at 800d41c0/c2 are corroborated by
800d1408..800d149c, including signed stepping and endpoint reversal. The
800d41be flag suppresses one cursor call and is cleared only inside the tool
dispatch block. Terrain/patrol tool bodies and preview rendering remain raw.

Read-only T1 revision 78c1d9725eb5bd7da87b974ab87a3395f36619d8,
src/trial.exe/EditTrialCharacters.c and mission_editor.h, was consulted for
placement/editor context. T1 uses a different loop, selection palette, terrain
layout and protection rules; no body or field layout was transferred. The
earlier recorded PC, glitch-research and viewer revisions remain background
provenance, with no additional imported code, asset or runtime capture here.

tools/check_trial_editor_actors.py links fifteen exact module units and all three
complete nonmatching drafts into an independent source arena. It checks original,
rebuilt and source executions, returning ABI, full owned memory and ordered
calls/events. Its 3,600 cases comprise 189 first-match/free-slot/narrowed-kind
lookups, 542 placement/relocation/support/full-pool cases, 640 objective/kind
deletions, 728 facing/patrol-entry cases, 1,280 palette/repeat cases and 221 actual
dispatcher cases, including five supplied callback mutations. The memory guard
includes the unchecked slot-255 kind read and route counts up to 255 crossing
record boundaries. Same-cell relocation preserves the lost cell reference;
full-pool lookup failure preserves the untouched repeat counter; deletion
preserves the early sentinel-adjacent read and signed population wrap.

Carried input adds 64 calls through the actual tool dispatcher and 228 ordered
events. It creates, rotates and deletes a normal placement, reuses its slot,
repeats palette input, creates then relocates a unique kind without incrementing
population again, toggles modes/validates and enters patrol editing. Explicit
postconditions check both old/new cell references, population and patrol mode.
The unrecovered patrol-edit boundary supplies its return to actor mode before
the dispatcher's exit request is checked. Camera/cursor, placement lookup,
packed route traversal, validation/step predicate, clamp, rotations and SDK
sine/cosine execute. Terrain/patrol editing, sound and final SDK view publication
are supplied; this establishes neither rendered editor output nor ordinary play.

Required check-all retains all thirteen byte-exact images. Test passes 34 tool
tests and 248-file Python lint/format checks. Camera regression retains 407/2,736
camera/cursor cases, four mutations and 385 carried calls / 313 events. The
inventory now reviews eighteen of 42 provisional entries with no gaps/conflicts,
54 external call targets and no data-pointer targets without entries. Twenty-four
proposed bodies remain unreviewed. This increment adds two exact functions /
380 text bytes / two units; initialized-data, assembly and ordinary-play
coverage are unchanged.


## Exact result-number drawing and full-word results input

Starting from local `7da595f`, the pinned JP GAME.EXE, SHA-256
3bbc636c1d18dba2827b61dab84ae247218d7073eab7482ce382d15402dd829b,
supplies DrawResultNumber at 800643c0..80064494 / 212 bytes. The complete C body
now lives at src/game.exe/result_number.c. Its explicit empty-text guard and
cursor do/while loop reproduce every instruction, including the 32-byte frame,
under the existing profile and ResultNumberSprite GP binding. No partial byte
replacement, compiler option change or assembly workaround is involved.

The original result-screen callers at 8006380c onward corroborate the text and
signed-short coordinate interface. Glyph selection preserves unsigned plain char,
space advancement, '+'/'-' indices ten/eleven, eight-unit X increments, wrapped
texture V and reloads of the live global sprite after DrawSprite. The initial V
is restored through whichever sprite pointer is live when the loop ends. Existing
number-only checks include all 255 nonzero character values, an empty string,
embedded NUL, signs/spaces, zero/large heights, coordinate overflow and callbacks
that replace the sprite pointer or edit a future text character.

RunResults remains nonmatching at 8006343c..800643c0 / 3,972 retail bytes; its
revised draft emits 3,940. The rank-height sequence at 800637c0..8006380c uses
unsigned division by seven followed by halving for the sprite origin. The earlier
expanded quotient expression was mathematically equivalent but obscured that
operation. Ordinary `h /= 7` recovers the intended scalar calculation. The
rank-coordinate and final rectangle/background assignments now follow the
retail order. Instruction selection, register allocation and other scheduling
differences remain, so this routine contributes no exact C coverage.

At 800642d0 retail copies the entire incoming S7 word, narrows the new pad result
at 800642d4/800642dc and tests the prior word at 800642d8. The prior draft's short
local instead discarded the prior word's upper half, accepting an initial key
when a caller supplied a nonzero word such as 00010000. The source now separates
the int previous-input latch from the current decoded buttons and updates it
after the decision. Its pinned compiled body retains incoming S7, tests all bits
on the first poll and narrows each new ReadPadPorts result. S7, stack and GP are
restored on return. This deliberately retains the uninitialized first-poll quirk;
it does not add a zero initial state or hide a register mismatch in the fixture.

Read-only PC revision c3bbf1f12635002f6675aaee298b5d48813cbf2e,
private/tenchu2-campaign-20261108/jp-game-module/c/8006343c.c, was consulted for
control-flow context and its retained unaff_s7 observation. The existing private
jp-results-oracle.jsonl in that directory supplies the same 600 saved scoring,
record and reward cases. T1 revision 78c1d9725eb5bd7da87b974ab87a3395f36619d8,
src/main.exe/STAGE.C, remains scoring context only; no T1 algorithm or layout is
substituted. The previously recorded viewer and glitch-research revisions remain
background provenance, with no new imported code or capture from either.

The owned checker now runs 28 complete calls in addition to the 600 phase cases
and 22 number cases. Four initial S7 words (00010000, 80000000, ffff0000 and
12340000) are tested on both pages with press/release/press input; the final
supplied pad value 00010008 verifies new-value narrowing. The old source fails
the new ordered-event comparison; the corrected draft passes without changing
the original or rebuilt images. Whole guarded state, rows, resource/drawing
order, return values and RNG remain checked. TIM parsing/preparation, formatting
and RNG execute; files, allocation, GPU operations, pad/VSync and sound remain
supplied. This establishes no ordinary-input capture or rendered results screen.

All thirteen rebuilt image comparisons and 34 tool tests pass, as do Python lint
and format checks for 248 files. The increment adds one matching C function /
212 text bytes / one GAME unit; it adds no data or handwritten assembly coverage.
Assets, private exports, compiler variants and generated listings remain ignored.


## Main mission-map tables and exploration consumers

Starting from local `830b49e`, the pinned JP GAME.EXE, SHA-256
3bbc636c1d18dba2827b61dab84ae247218d7073eab7482ce382d15402dd829b,
supplies two source data units. src/game.exe/mission_map_data.c owns
80083d44..80083efc / 440 bytes: ItemMarkerPositions at 80083d44 (24),
ItemMarkerColors at 80083d5c (24), MapExplorationScales at 80083d74 (48),
MapExplorationLayerData at 80083da4 (248) and MapExplorationLayers at 80083e9c
(96). src/game.exe/mission_map_command.c owns MissionMapRevealCommand at
80084018..80084028 / 16 bytes. Both full data sections match independently;
the ordinary whole-image link also preserves every surrounding raw byte.

The reviewed DrawMissionMap body at 80058ae0 / 2,084 bytes and exact UpdateItems
at 800529f4 corroborate both consumers' signed coordinate division, signed short
scales/anchors, arithmetic shifts and strict Y threshold comparison. The layer
record layout is three signed shorts and an unsigned packed origin. MAP_ORIGIN
exposes its low-byte X/high-byte Y pixel coordinates in each initializer. The
24 table pointers partition 31 consecutive records: map four spans six, map
twenty-two spans three, and every other map spans one. The pointer values,
record extents and both callers agree; no T1 layout is inferred from similar names.

The source preserves separate duplicate records for maps 0/17 and 2/3, the zero
scale for map seven, and all terminal -32760 values. The last height is not a
sentinel: equality or a lower quotient advances beyond the map's normal records.
Keeping a contiguous data array preserves those subsequent reads. Marker slots
zero through four serve colored rice; slot five is republished from the player
by the draw routine. src/game.exe/item_colored_rice.c, item_pool.c and
resurrection.c corroborate the mutable marker pointers, while rendering reads
the red/blue/yellow/purple/gray/player-green colors. All unused color bytes and
initial null pointers are retained.

The reveal-command source preserves seven masks followed by -1. The renderer
tests a bitwise intersection with newly pressed input and does not stop indexing
at that last entry. Existing tests exercise progress eight and the neighboring
raw word too; the new unit claims only the proven sixteen-byte command extent.
The remaining following data is neither folded into this array nor reinterpreted.

The JP image and already reviewed local consumers are the primary evidence.
Previously recorded read-only revisions remain unchanged: T1 78c1d9725eb5bd7da87b974ab87a3395f36619d8,
PC c3bbf1f12635002f6675aaee298b5d48813cbf2e, glitch-research
05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511 and viewer
677cdc1f37710eec17b0479e7714dc3be09f2003. T1 src/main.exe/ITEM.C was consulted
for item/map context; no sibling implementation, map geometry, palette or capture
was transferred in this increment.

tools/check_mission_map_data.py reuses the complete item updater, guarded memory,
saved-register/stack/GP checking, scalar exploration oracle and actual movement/
SDK arithmetic. A temporary source translation unit includes mission_map_data.c
and item_update.c; the linker places its C tables at 801a8000 and resolves all
24 internal layer pointers there. The checker verifies the whole independently
compiled data payload against the original fields with expected pointer relocation.
It supplies those actual C bytes to the independent source execution, while the
original/rebuilt machines retain original addresses. Complete guarded state,
ordered movement calls and resulting 45-byte explored grids agree across all
636 cases: 496 cover every layer with four coordinate offsets/four yaws, and
140 cover both sides/equality of the seven internal height thresholds, including
truncation near negative values. The scalar fixture's configurable layer budget
allows the six-floor map while retaining its earlier four-layer default; it does
not alter the recovered updater or impose a retail termination policy.

Carried exploration adds 72 real updater calls across maps four/twenty-two in
both layer orders and all four cardinal yaws. Each call retains the previous
bitmap, verifies that no explored bit is lost and compares all owned memory and
events with independently linked C. Item lists are empty, held models absent
and aiming disabled. This establishes exploration arithmetic/data fidelity, not
item dispatch integration, rendered-map output or ordinary play.

Existing renderer tests pass 165 map/layer/marker, 55 arithmetic/alias, 274
reveal/tick, six callback and three deliberately bounded unterminated-search
cases, plus 22 carried command steps. Existing item tests pass 542 complete
updates and eighteen held-model sequences. All thirteen rebuilt images, 34 tool
tests and 249-file Python lint/format checks pass. The increment adds two C data
units / 456 initialized bytes, no recovered functions or text, and no assembly
or ordinary-play coverage. Generated source wrappers, binary payloads, compiler
experiments and disassembly remain ignored.


## Mission item unlock table ownership (2026-11-25)

`src/game.exe/mission_item_data.c` recovers the JP GAME.EXE initialized span
80083f70..80084018 as 24 MissionItemPlacement records followed by the 24-by-three
MissionItemIndices table. The exact retail identity remains
`3bbc636c1d18dba2827b61dab84ae247218d7073eab7482ce382d15402dd829b`.
The existing exact PlaceMissionItemUnlocks body at 80051dac..80051f64 proves
the unsigned coordinate/item widths, three-byte map stride, cached selected
character, stock gate, 127 selection threshold and separate record-five lookup
for map thirteen/character two. Adjacent ItemHandlers and MissionMapRevealCommand
ownership delimit the complete 168-byte span. The mission controller's armor/
model branches corroborate character order as Rikimaru, Ayame, Tatsumaru.

Read-only reinspection of `../tenchu-shinobi-gaisen-pc` at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`, ignored
`private/tenchu2-campaign-20261108/jp-controllers/c/80051dac.c`, corroborates the
earlier analysis seed. Its omitted constructor argument remains resolved by
retail instructions and the existing exact C body. No sibling implementation,
capture, binary payload or generated analysis is added to this repository.

Every one of the 24 records is reached: 37 primary map/character selections
reference all but record five, which supplies the extra map-13/Tatsumaru pickup.
The packed coordinates retain `(byte - 127) * 1000 + 500`; the caller leaves the
fourth VECTOR word untouched and construction copies it. Stock 255 alone permits
placement. The 127 rows are ordinary threshold inputs; the code remains unchecked
for malformed maps, characters and indices, as covered by the existing fixture.

`tools/check_mission_item_data.py` reuses the existing item-unlock instruction
fixture and independently links the data with its actual placement consumer.
Construction and collection are separately linked into the same source run.
The linked 168-byte payload is checked in full, and the original data location
contains inactive selections during the relocated run. All owned gameplay
buffers, table guards, ordered calls and returning ABI agree on 440 placement
cases and 72 complete lifecycles / 326 carried calls. The cycles collect all
selected pickups and recheck persistent stock both before and after pool reset.
Terrain replies, model drawing, action changes, selection and sound are supplied;
item/collision ownership, contact iteration, notification and refresh execute.
This establishes CPU/source-data fidelity, not actual terrain acquisition,
rendered pickups or ordinary-input play.

The shared expected-state placement method now accepts optional table addresses;
its default addresses and earlier cases are unchanged. Existing regressions pass
118 construction, 233 placement, 233 collection cases and 44 lifecycle steps.
All thirteen images remain exact; 34 tool tests and 250-file Python formatting/
lint pass. This adds one data unit / 168 bytes, with no new function/text,
assembly or ordinary-play coverage.

The same review consulted `../tenchu-decomp` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
`src/main.exe/ITEM.C::ReqItemLaunch` and
`src/main.exe/EFFECT.C::DrawAfterimage`, for the remaining T2 projectile stack
differences. T1's two trail endpoints and separate projection path provide no
evidence for a third T2 vertex or eight bytes of unused local storage. Fresh
scope/inline-helper experiments remain ignored and no speculative source change
is incorporated.


## Editor terrain-placement predicate (2026-11-25)

`nonmatching/trial/mapmake.bin/terrain_place.c` recovers the complete JP
trial/mapmake.bin body at 800d2de0..800d3240 from retail instructions. Module
identity remains `6ecf1f646eae7d4daf1d4a2405f12f0193636f6eae12fa750b264198bda71528`.
Its actual EditTrialTerrain call at 800d1cb4 supplies the signed cursor column,
row and selected group's first halfword. These calls and the predicate establish
the TrialTerrainGroup.kind field, the retained brush at 800d41e0 and the signed
group selection at 800d4062. Kind 64 reads tiles[0] as an object-definition index;
the other variant consumers use it as a terrain-definition index. Existing exact
variant cycling now uses the established kind name without changing bytes.

The predicate creates four adjacent-cell pointers, with north/west/east/south
traversal after exact-edge suppression. Categories 1/4/8/32 select neighbor masks
0x98 or 0x460 with distinct brush/occupancy gates; category 64 retains special
0x1000/0x2000 object flags and the separate current-cell 0x4ce/height gate.
Category 16 checks the placement byte. The default path checks an empty cell
before brush height/action compatibility. No coordinate/index bounds or new
object validation are introduced. The complete source compiles to 1,112 bytes
against 1,120 retail bytes, with remaining branch/register choices; it is not
installed in the matching build.

`tools/check_trial_terrain_placement.py` independently links the draft and exact
variant application. All 5,845 leaf cases agree with retail and rebuilt code,
including guarded state, returning ABI, individual neighbor bits, occupied
cells, independent brush/cell heights, edge suppression, short narrowing and
unchecked signed indices. The separate paint sequence executes the still-raw
EditTrialTerrain caller for 64 carried calls, observing 37 accepted edits,
27 rejections and 164 ordered gate/application/sound events. Only sound is
supplied. The caller uses retail differential evidence; its enclosing behavior
has not been claimed as independently recovered C. These authored CPU checks do
not establish rendered terrain, ordinary editor input or complete editor logic.

Existing editor regressions pass all eight maps, 4,683 actor-kind, 1,568 terrain,
96 cursor, 384 rotation, 416 patrol and 48 carried edit/pack cases. All thirteen
images remain exact; 34 tool tests and 251-file Python lint/format pass. The
module census now reviews nineteen of 42 provisional entries without overlaps
or gaps, while exact C/data/assembly and ordinary-play totals are unchanged.
Generated disassembly, m2c analysis and compiler experiments remain ignored.

The same review rechecked `../tenchu-decomp` read-only at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
`src/main.exe/THINK.C::think_alarm_reaction_`, `Think4contact` and `Think4chase`,
for the main corpse-reaction register gap. Their related chase calculations do
not establish T2 local types or allocation. No T1 implementation is imported for
this predicate and no corpse-reaction source change is incorporated.


## Campaign sequence and mission-start ownership (2026-11-25)

`src/game.exe/campaign_data.c` recovers the JP GAME.EXE span
80084b2c..80085b9e as 259 SequenceRecord entries and 33 signed mission starts.
Image identity remains
`3bbc636c1d18dba2827b61dab84ae247218d7073eab7482ce382d15402dd829b`.
The pinned compiler emits exactly 4,210 data bytes; the following two bytes are
not claimed. RunCampaign at 80062310 establishes the sixteen-byte stride,
unsigned phase/resource/success loads, signed sequence narrowing and three
eleven-halfword start rows. RunMission at 80064a34 establishes the low-nibble
objective and signed four-halfword parameters. Existing preparation and item
initialization provide independent consumers of the starts and sequence data.

Read-only `../tenchu-shinobi-gaisen-pc` at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
`crates/tenchu-assets/src/tenchu2/campaign.rs`, corroborates the table extent,
mission starts and objective interpretations. Its parser bounds and optional
links are not imported into retail C. The new enum names and parameter comments
are verified against the actual campaign dispatch and mission condition bodies:
cell-space reach regions with strict vertical tolerance, unseen failure,
strictly-below-half health, three-kind defeat targets and kill totals. No T1
sequence implementation or type identity is claimed.

The table retains all explicit links and signed fields, including nonsequential
insertions through rows 252/255/256/257, shared ending rows 253/254, the zero row
258 and Tatsumaru's four -1 starts. Record zero is a valid initial entry, while
zero links follow the original phase/failure handling. No link normalization,
extra bounds check or invented sentinel traversal changes those rules.

`tools/check_campaign_data.py` independently links the C table with its real
campaign and mission consumers. The original table bytes are poisoned in source
runs; the complete relocated payload and both original/relocated guards are
checked. The existing scalar campaign oracle now accepts explicit table/start
addresses and a fixture iteration limit, retaining all prior defaults. All
6,216 transition cases and 232 complete routing checks pass original, rebuilt
and relocated source: 9,832 phases and 20,420 ordered events. Phase routines,
pack loading and executable handoff are supplied, so these are routing checks,
not played campaigns or completed executable integration.

All 56 gameplay records also run through actual mission control in 112 pending/
completed cases, with 77,639 ordered events. The fixture independently requires
the expected objective/outcome bytes and target pointers, including all three
targets for row 147. Pending cases stop before the second frame's condition
evaluation; successful cases execute the countdown and cleanup. Full owned
state agrees, including immutable tables. Resource, actor and presentation
boundaries use the existing mission fixture; SDK formatting, clearing, TIM
parsing and direction arithmetic execute. No ordinary-play evidence is added.

Existing private JP records under
`../tenchu-shinobi-gaisen-pc/private/tenchu2-campaign-20261108` remain read-only.
Regressions pass all 483 campaign routes, 240 population records, 1,800 objective
records / 19,944 steps and 600 carried-state/time exits, alongside 399 routing,
37 event-wrapper, 346 lifecycle/pause/reset and 1,200 music/radar cases. All
thirteen images remain exact; 34 tool tests and 252-file Python lint/format pass.
This adds one data unit / 4,210 bytes and no function/text, assembly or ordinary-
play coverage. Binary payloads, fixture wrappers and compiler outputs stay ignored.


## Complete terrain-editing controller (2026-11-25)

Starting from local `f33d0ff`, `src/trial/mapmake.bin/terrain_edit.c` recovers
EditTrialTerrain at 800d163c..800d1fc8, called by ControlTrialEditorTools at
800d154c. The authoritative JP module retains SHA-256
`6ecf1f646eae7d4daf1d4a2405f12f0193636f6eae12fa750b264198bda71528`.
The complete body matches all 2,444 bytes with the existing pinned -G0 profile;
no register pins, padding, instruction patches or compiler exceptions are used.
The paint path applies the model just written into the destination cell, as
established by the retained byte value in the original instructions. Reading
the brush model again would produce a different aliasing/reload sequence.

Read-only `../tenchu-decomp`, revision
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
`src/trial.exe/EditTrialTerrain.c`, provides the separate terrain/ornament-layer
concept and input context. T1 owns an entire modal rendering/input loop with
two-byte cells; T2 splits rendering, camera, cursor and tool controllers and
uses twelve-byte working cells. No T1 implementation, structure identity or
matching function identity is asserted. The name describes the proven T2 role.

T2 checks establish three newly named globals. The palette renderer at
800cf5e4 uses the selected group minus the short at 800d4064 to position the
five-icon strip; this is TrialEditorTerrainColumn. The terrain renderer at
800ce7c0 tests 800d41bc, calls UpdateTrialTerrainLighting at 800ce844 and then
clears the flag; this is TrialEditorTerrainChanged. Initialization at
800cd16c..800cd188 establishes the preview cell at 800d41d0 with model 255 and
byte nine zero. Palette changes clear that same byte; its deeper meaning remains
unresolved rather than being given an invented semantic field name.

Palette selection copies a halfword from offset two of TrialObjectDefinition.
The existing collision/object consumers read the low byte as height. A union
now expresses both observed access widths without changing the four-byte
record layout; the unknown high byte remains unknown. The footprint function,
terrain-node draft and object-initialization draft retain their byte accesses.

The recovered controller preserves exact pressed-button comparisons, modifier
priority, forward-before-back palette repeat, signed-short index/counter wrap
and the even-GameTick gate. Full signed group selection chooses the category,
while the narrowed brush model chooses the tile. Terrain and object rotations
update the brush only when their respective identities match. Successful variant
cycling copies variant, tile and heights but leaves brush action unchanged;
repeated painting omits the brush-model identity guard. Object placement/removal
retains terrain-change and repeated-paint flags. Terrain painting applies the
selected variant, conditionally removes incompatible objects, then copies all
twelve cell bytes into the brush. Ground erase sounds before resetting the
cell, while object erase updates the count/layer before sound. Final held-input
and repeat-counter reads remain live after sound callbacks.

`tools/check_trial_terrain_edit.py` executes the original image, exact rebuild
and sixteen independently linked matching module units plus the complete
placement-predicate draft. Actual placement, variant cycling/application and
packing execute; only sound is supplied. Scalar expectations cover complete
owned state, guarded maps/tables, ordered calls and returning ABI. Cases include
modifier/input priority, both rotations, occupied cells, object-count boundaries,
all eight synthetic groups, height/action/compatibility gates, exact
brush aliasing, signed palette indices and callback mutation. A 128-step edit
sequence carries map, brush, count and repeat state through eight real pack
calls. These are authored CPU/source checks, not rendered-map or ordinary editor
play evidence. Generated analysis, disassembly, fixtures and binaries stay ignored.

All 3,732 controller cases, sixteen signed/narrowed palette cases, five live
sound mutations and 136 carried edit/pack calls / 218 events pass retail,
rebuilt and independent C. Placement regressions retain 5,845 cases and 64
carried paint calls / 164 events; editor helper regressions retain eight maps,
4,683 actor-kind, 1,568 terrain, 96 cursor, 384 rotation, 416 patrol cases and
48 carried edit/pack calls. The shared-field collision regression executes
241 independent units: 128 node, 72 cell and eight publication cases, followed
by six complete map builds/cleanups and 384 collision queries. Required
check-all passes all thirteen images; test passes 34 tool tests and 253-file
Python lint/format. The module inventory has twenty reviewed of 42 provisional
entries, no gaps or conflicting extents, and 54 unresolved external/internal
call targets. Coverage adds one exact body / 2,444 bytes / one unit; data,
handwritten assembly and ordinary-play coverage are unchanged.


## Main controller mappings and actor command tables (2026-11-25)

Starting from `c376a44`, two GAME.EXE data units recover 480 initialized bytes
from the pinned JP executable (SHA-256
`3bbc636c1d18dba2827b61dab84ae247218d7073eab7482ce382d15402dd829b`).
`src/game.exe/pad_button_data.c` owns 80081454..80081544: four fifteen-record
PadButtonMap arrays at 80081454/80081490/800814cc/80081508. Each contains fourteen
physical-to-logical masks and a zero sentinel. ReadPadPorts at 80015d38 proves
the four-byte stride, active-low packet decoding, unsigned physical mask read,
logical OR and zero termination. RunMission selects these four exact bases
from the saved control scheme and restores the default mapping on exit.

`src/game.exe/actor_command_data.c` owns 80083410..80083500 as three five-record
arrays. Existing standing/ready/crouch/wall/jump consumers establish the bases
80083410/80083460/800834b0; the next owned ActorStateHandlers table starts at
80083500. Every command is a signed short followed by seven signed-short input
slots. Inputs are compared newest first until zero, while command -1 terminates
the table. Standing has four repeated-direction patterns; crouching has four
R1-held direction/release/direction patterns. The final table has jump 0607 and
ready attack 0910, its sentinel, and two unused zero records. Those records are
preserved, without introducing a command-zero sentinel or extending the scan.

Read-only comparison sources:

- `../tenchu-decomp` at `78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
  `src/main.exe/PADCMD.C`, `padcmd.h` and `game_types.h`: context for command
  generation and alternative button mappings. T1 has a different command
  representation, termination, ids and button encoding; neither its values nor
  types are transferred into T2.
- `../tenchu-shinobi-gaisen-pc` at
  `c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
  `crates/tenchu-assets/src/tenchu2/commands.rs`: corroborates fixed sixteen-byte
  records, signed command termination and zero-terminated input sequences. Its
  256-row parser limit and input validation are not imported into retail C.

The same raw command/mapping bytes were compared in TRIAL.EXE at
8007913c..8007922c and 80077180..80077270. This increment owns only the GAME
copies; the separate trial data ownership and independent-source fixture setup
remain open. During selection, SplineBasis was also inspected in both images
and found equal, but no motion-data ownership is claimed in this increment.

`tools/check_input_tables.py` compiles the actual pad decoding, input copying,
history, command recognition/injection, AI command wrapper and ready controller
with both source tables linked at independent addresses. It verifies all 480
compiled data bytes against the retail payload, poisons the original tables in
source runs, and checks full owned state, table/buffer guards and returning ABI.
Only SDK transport and the ready controller's status gate are supplied. Existing
memcpy/memset code executes; the ready cases exercise command selection, not
its other movement, attack, terrain or audio paths.

All 808 mapping/analog cases cover the four schemes, every individual physical
bit and two-bit chord, all-held/released input and analog threshold combinations.
The 155 recognition/injection cases check every command, perturbed histories,
unknown and narrowed ids, exact one-word consumption and AI table selection.
AI uses the jumping table only for command 0910; other ids use standing,
including unrecognized crouch/jump requests. The twenty ready-controller cases
preserve standing-before-jump priority and the recognized 0607 history being
consumed even though the ready controller rejects that action.

Another 200 carried sequences execute 4,000 input ticks through actual packet
mapping, pad reads, history and command consumption. Every command runs under
each control scheme, with zero/one/seven/eight/nine-frame release gaps and ten
additional released frames. Equal consecutive presses require an intervening
release; age exactly eight clears history. Previous state feeds every subsequent
call. These are authored CPU/source-data checks, not captured pad input,
ordinary-play evidence or a completed controller/device integration claim.

Existing regressions retain 342 port-decoder, 517 pad-input, eight history,
31 vibration and seven lifecycle cases; command recognition/injection also pass.
Standing/status retain 1,175/2,435 cases, and crouch/carry/wall-entry retain
1,283/312/441 cases plus 100 vector and forty pickup cases. Required check-all
passes all thirteen images; test passes 34 tool tests and 254-file Python
lint/format. This adds two data units / 480 bytes, with no change to matching
function/text, assembly or ordinary-play coverage. Generated fixture wrappers,
compiler output and original/rebuilt image payloads stay ignored.


## Main Hermite basis ownership and coefficient semantics (2026-11-25)

Starting from `500bbcf`, `src/game.exe/spline_basis.c` owns 264 exact initialized
bytes at 80081d54..80081e5c in the pinned JP GAME.EXE. The immediately following
WeaponDefinitions span is already owned separately. GetSpline at 8001b468 uses
a five-bit fraction and eight-byte stride; the reviewed EvaluateSpline body at
8002f628 reads four signed coefficients. Its first three weights form the GTE
vector for key0, key1 and the start tangent. The fourth weight multiplies the
end tangent separately on the CPU before the existing logical shift and final
short narrowing. It is a meaningful coefficient, not padding.

SplineBasisRow now names those four halfwords. The size/alignment and all caller
instructions remain unchanged; the existing 204-byte handwritten evaluator is
still counted separately. SPLINE_FRACTION_SCALE and SPLINE_BASIS_ROWS name the
proven 32/33 constants in gameplay and event interpolation without replacing any
arithmetic or adding bounds checks. The 33 rows include both endpoints.

Every coefficient exactly equals the corresponding cubic evaluated at n/32,
scaled by 4096 and truncated independently toward zero. With integer n, the
numerators over eight are:

- start position: 2*n^3 - 96*n^2 + 32768;
- end position: -2*n^3 + 96*n^2;
- start tangent: n^3 - 64*n^2 + 1024*n;
- end tangent: n^3 - 32*n^2.

Consequently some position pairs sum to 4095, and negative end weights must not
be rounded downward or combined into a normalized interpolation expression.
This is a checked mathematical description of the authored table, not a claim
that the game computes it at runtime. The C retains explicit original values.

Read-only comparison sources are `../tenchu-decomp` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, `src/main.exe/ACTION.C`,
`game_types.h`, `main.exe.h`, `src/menu.exe/ACTION.C`, and
`reference/psxsym-data.tsv`. They corroborate the four-weight Hermite role and
33-row convention. T1 uses a different spline control layout and cached table
row, so neither its implementation nor its debug identity is asserted for T2.

Read-only `../tenchu-shinobi-gaisen-pc` at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
`crates/tenchu-assets/src/tenchu2/motions.rs`,
`crates/tenchu-core/src/motion.rs` and `tenchu2/motion.rs`, corroborates the table
extent and the split MAC/end-tangent evaluation. Its validation and widened
intermediate behavior are not imported. Existing `private/tenchu2-campaign-20261108/`
`jp-motion-library.json` and `jp-pose-oracle.jsonl` are read in place, never copied
into source control. The unchanged check_motion.py fixture supplies their format
and bounded COP2/matrix-publication hooks as previously documented.

`tools/check_spline_data.py` compiles the table with actual playback, tangent,
seek, selection and overlay C at independent addresses. All 264 compiled bytes
must agree with retail and with independently evaluated integer cubics. Source
runs overwrite the original table with unrelated values; full tables and both
guards are checked after every call. The checker also verifies returning ABI.
The evaluator still uses its original reviewed instructions with the existing
COP2 hook, while matrix publication is supplied.

All 152 evaluator, 110 tangent/seek and 176 playback cases pass retail, rebuilt
and independent C. Another 796 calls carry the key cursor forward and backward
through every fraction in three adjacent intervals, with durations that include
the original signed-byte tangent-interval wrap, and out-of-duration early exits.
Complete key/control/output buffers and guards agree; output padding remains
untouched. All 1,191 JP clips / 13,213 recorded pose states also pass independent
C with the original coefficient table poisoned. These records exercise saved
selection, overlay, seek and carried playback, not ordinary input-driven play.

The story regression retains 1,754 tangent, 4,320 interpolation and 860 caller
cases, including aliases and source restoration. All thirteen images pass
check-all; test passes 34 tool tests and 255-file Python lint/format. This adds
one data unit / 264 bytes and no matching function/text, assembly or ordinary-
play coverage. The equal TRIAL table remains outside source-data ownership.
Generated fixture wrappers, compiler output, private clip/pose records and image
payloads remain ignored.


## Main camera pose, selector and origin data (2026-11-25)

Starting from `344a00b`, `src/game.exe/camera_data.c` owns all 2,788 initialized
bytes at 80084028..80084b0c in the pinned JP GAME.EXE. The five consecutive arrays
are 22 pairs of CameraPose records (1,408 bytes), five idle mode words (20),
32 ready mode words (128), seven groups of four stealth poses (896) and seven
groups of three VECTOR origins (336). The following two mutable smoothing
descriptors remain raw; their fourteen-byte type and sixteen-byte spacing still
need separate ownership. No alignment or unexplained state is silently absorbed.

The reviewed UpdateCamera caller at 80060ad0 selects standard rows by mode and
the actor's weapon-drawn flag, with special swim, death, hold and reverse paths.
TransformCameraEndpoints at 8005f538 and SolveCameraPlacement at 8005ff7c establish
the four points as two reference endpoints and two near/far eye endpoints.
SelectStealthCamera at 800608f0 uses the three character variants and generic
variant three, preserving its preferred coin, randomized seven-row search and
fallback. The endpoint routine uses the actor or target model root and rotates
the origin X/Z components separately before adding the Y offset. Exact caller
loads, shifts and strides verify each element width and table boundary; mode
three remains numerically identified rather than assigned an unproven name.

The source preserves every vector pad, all zero/duplicate rows and physical array
adjacency. Idle's action mask is fifteen although it has only five authored
entries: indices five through fifteen read the start of the ready table. Ready
masks with thirty-one. The stealth action mask and signed character-less-than-
three check are also left unchecked; negative character values are not clamped.
The new fixture exercises character -1 reading preceding table entries where
the complete access remains inside this owned span. It does not claim to bound
every invalid actor/action combination.

Read-only comparison sources are `../tenchu-shinobi-gaisen-pc` at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
`crates/tenchu-assets/src/tenchu2/camera.rs`, and `../tenchu-decomp` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, `src/main.exe/CAMERA.C`.
The PC parser corroborates the five table extents; its validation, narrowed mode
representation and omission of vector pads are not imported. T1's named camera
poses provide role/comparison context, not T2 identity or data values. Initializers
come from the hash-verified JP image and are retained as typed readable C.

`tools/check_camera_data.py` independently links the tables with the exact stealth
selector and complete endpoint/dispatcher drafts. Source runs overwrite the
original tables with unrelated bytes and check the full relocated payload and
both sets of guards after every call. The existing camera machine supplies its
bounded GTE model; the scalar matrix expectation reuses the already documented
`check_story_camera.py::rotation_matrix`. Actual SDK rotation, transformation,
trigonometry and RNG code executes. Terrain pitch/height, posed model-root lookup,
clip replies, final placement, view publication and color effects are supplied.

All 976 endpoint cases check all 44 standard and 28 stealth poses, all 21 origins,
actor/target roots, generic kind-19 behavior, character-height differences and
cardinal/noncardinal rotations. Full output VECTOR pads remain untouched. All
1,024 dispatch cases cover every low-byte idle/ready action and both weapon states,
including mask aliases, the five-entry idle overrun and previous-stealth mode.
Two sequences carry actual view, last-mode and counter state through 288 updates.
Another 568 selection cases execute real endpoint transforms through preferred,
search and fallback paths, checking ordered clip inputs, selected full poses,
RNG state, negative character indexing and target/generic variants. All owned
actor, input, camera, root and output buffers, guards and returning ABI agree
between retail, rebuilt and independent C.

The supplied clip boundary checks the defined endpoint XYZ values; uninitialized
local VECTOR pads remain outside that boundary. The separate strict whole-camera
draft replay's 148 ray-pad discrepancies are still unresolved and are not masked,
reclassified or counted as passes here. Direct endpoint outputs check all four
words of every VECTOR. These authored source/CPU checks do not establish rendered
camera behavior or ordinary play, and neither draft gains exact C coverage.

Existing regressions retain 72 terrain-pitch and 267 wall-push cases, 416 actual-
math/283 supplied-math smoothing cases, three overflow traps, 232 mode/alias cases,
790 clipping cases, 832 selection cases and 112 initialization cases. All 5,520
existing JP camera records pass retail/rebuilt and independent initialization C,
with actual terrain/SDK math and guarded state. Private records remain at the PC
sibling's `private/tenchu2-campaign-20261108/jp-camera-oracle.jsonl`; the existing
ignored `.build/disc/volume.dat` supplies the verified JP terrain resources.
Required check-all passes all thirteen images; test passes 34 tool tests and
256-file Python lint/format. This adds one data unit / 2,788 bytes and no matching
function/text, assembly or ordinary-play coverage.

The main hurt and caltrop matching gaps were also reviewed before selecting this
data increment. The caltrop constructor still compiles to 836 versus 844 bytes:
the compiler forwards the newly stored speed while retail reloads it. Existing
scalar/type probes provide no justified fix, so no volatile annotation, artificial
reload or compiler exception is added. The remaining function drafts and their
instruction gaps stay open. Generated wrappers, compiler/disassembly outputs,
image payloads, volume data and replay records remain ignored.


## Complete trial patrol editor (2026-11-25)

Starting from `6ec5a96`, `src/trial/mapmake.bin/patrol_edit.c` owns
EditTrialPatrol at 800d276c..800d2de0, all 1,652 bytes in the pinned JP module
(SHA-256 `6ecf1f646eae7d4daf1d4a2405f12f0193636f6eae12fa750b264198bda71528`).
The exact tool dispatcher calls it at 800d1574, then moves the cursor only if
TrialEditorSkipCursor is clear. Actor editing establishes the retained placement
slot, route origin and initial facing. GetTrialPatrolPosition, the terrain-step
predicate and the mission runtime constructor independently corroborate the
packed command representation. The semantic name is recovered from those T2
callers and data, not from debug symbols.

The 164-byte placement has four header bytes and 160 command bytes. Each command
retains movement in bits 0..1, facing in 2..3, wait count in 4..6 and stationary
state in bit 7. Raw pressed inputs 2000/4000/8000/1000 return to actor mode, undo,
shorten a wait and lengthen/add a wait. Remapped cardinal inputs first change
facing and suppress cursor movement, then attempt a terrain-checked step. These
are exact-value tests; directional chords are not treated as individual presses.

The original instructions establish signed-short cursor/facing/placement globals,
byte route counts and signed-short camera deltas. Both scaled offsets are
narrowed before updating either eye or target vector. Wait edits retain separate
field writes and the seven-count cap; capacity is 160. The unchecked zero count
reads the byte immediately before the route array. Equality-only coordinate
edges, unchecked signed placement indices and reads beyond a malformed route's
capacity remain unchanged. Callback state is live, while the placement pointer
is retained across calls. The predicate's return narrows to a short.

Read-only comparison source is `../tenchu-decomp` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
`src/trial.exe/EditTrialPatrols.c`. Its turn-before-step, wait, undo and exit
semantics provide context, but T1 combines those with a different interactive
editor and explicit waypoint records. T2's packed bytes, capacity, input branches
and camera arithmetic come from its own instructions. No T1 implementation,
symbol identity or record layout is imported. Existing T2 source in
`include/trial_map.h`, `include/trial_editor.h`, the map module's `tool_control.c`,
`patrol_position.c`, `patrol_validate.c`, the complete `actor_edit.c`/`patrol_step.c`
drafts and `src/trial.exe/mission_patrol.c` supplies the reviewed local context.

The readable source matches with the unchanged pinned compiler after preserving
the two camera-offset evaluations, signed-short wait/facing locals and direct
last-command indexing. There are no dummy locals, instruction patches, forced
registers, padding or compiler-profile exceptions. The shared movement tail
preserves the separate command-field writes. The original full module and
generated compiler/disassembly outputs stay under ignored `.build/` paths.

`tools/check_trial_patrol_edit.py` reuses the existing guarded editor machine
and scalar expectations, replacing its supplied patrol boundary with execution
of the complete body. Actual tool dispatch, actor entry, cursor/camera controls,
route traversal and terrain-step checks run; the three existing actor/lookup/
predicate drafts also link independently and remain outside exact coverage.
Sound and final SDK view publication are supplied. All 3,880 command/edge/capacity
cases and 29 callback/narrowed-return cases pass retail, rebuilt and independent
C with complete owned state, guards and returning ABI checked. These include
all 256 command bytes, zero/one/full/malformed counts, invalid signed slots,
wrapped camera deltas, turn-only movement, blocked cells and live state mutations.

Another 347 carried real tool-dispatch calls / 1,392 ordered events enter patrol
mode through actor editing, build a closed route, grow/shrink waits, undo, reject
a blocked step, fill capacity, refuse further appends, exit and re-enter. Five
actual saved command arrays then feed the separately loaded runtime module.
The existing `tools/check_trial_placements.py::route_lifetimes` now accepts optional
routes and frame counts; its default four routes / eighty ticks each are unchanged.
The editor checker uses five routes / 512 ticks each. Actual heap allocation,
CreateTrialActorPatrol, GetActorPatrolInput and FreeTrialActorPatrols execute with
independently linked C, checking decoded records, owned state, ABI and cleanup.

Those 2,560 AI ticks supply waypoint-arrival positions/yaw, use the saved origin
(15,15), and suppress unrelated random idle actions. They retain open/closed
traversal, wait state and the original dangling patrol pointer after freeing.
This is a bounded editor-output/runtime-consumer check, not navigation physics,
rendered patrol evidence or ordinary editor/gameplay input capture.

Existing actor-editor, navigation and placement regressions pass, including
3,600 actor cases / 64 carried calls, 7,737 step cases / 34,195 validation predicate
calls and fourteen complete mission returns / 3,167 frames. The map module now has
seventeen exact C functions / 8,572 bytes plus four complete nonmatching drafts.
Its provisional 42-entry inventory has 21 reviewed bodies, no conflicting extents
or gaps and 54 call targets without local entries. The increment adds one exact
function / 1,652 text bytes and no data, assembly or ordinary-play coverage.
Required check-all passes all thirteen images; test passes 34 tool tests and
257-file Python lint/format. No binary, asset, RAM capture or generated output is
added to source control.


## Main map settings, animations, story overrides and view windows (2026-11-25)

Starting from `cd7a120`, `src/game.exe/map_data.c` owns 980 initialized bytes at
80083950..80083d24 in the hash-verified JP GAME.EXE. The consecutive arrays are:

- MapSettings at 80083950: 24 twenty-byte records / 480 bytes;
- MapTextureAnimations at 80083b30: 24 eight-byte records / 192 bytes;
- StoryMapOverrides at 80083bf0: nine twenty-byte records / 180 bytes;
- MapViewWindows at 80083ca4: eight sixteen-byte records / 128 bytes.

The following IdentityMatrix remains outside this unit. The source owns no
alignment padding, binary blob or unrelated data. Initializer values come from
the pinned JP image, not generated runtime samples or a sibling's approximations.

The reviewed T2 LoadMapTextures (80047fbc), LoadMissionMap (800482f4), LoadStoryMap
(80048e5c), DrawMap (8004c764), UpdateMapVisibility (8004b53c), UpdateMapStreaming
(8004be14) and InitMapTextureAnimations (8004814c) establish the fields and uses.
Settings contain signed full-word draw distance, unsigned flags and two signed
halfword RGB triples. Flag 0x1 retains loaded cells and permits the all-loaded latch;
flags 0x2/0x4 enable sky/backdrop resources; flag 0x8 rotates the first sky model on even
ticks. The named flag constants replace those same numeric tests without changing
instructions. The first color row applies at camera pitch >=224, the second below;
the color-effect branch's existing narrowing/blue limit is unchanged.

MapTextureAnimation names the target palette Y and three source palette rows.
Its eight-byte layout replaces the anonymous four-short representation without
changing ABI or the matching caller. A target of -1 disables both effects; other
values remain unchecked. The original frame order 0,2,1,0,1,2,0,1 and intervals
3,1,2,4,3,1,2,1 remain in the consumer. All 24 rows, including eleven disabled
entries and duplicate palette definitions, are explicit.

The story override loop scans exactly nine records for CurrentResource, changing
the header's X/Z bounds for target 1 or the second region's X/Z bounds for target 2.
Y fields remain untouched. The directional windows are inclusive signed cell
offsets, selected by ((yaw+0x700)&0xfff)>>9. Their four equal pairs and the original
edge clamps are preserved. No authored row is discarded as redundant and no
index/resource validation is added to the engine.

Read-only comparison source is `../tenchu-shinobi-gaisen-pc` at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
`crates/tenchu-assets/src/tenchu2/edition.rs`,
`crates/tenchu-assets/src/tenchu2/level.rs` and
`crates/tenchu-assets/src/tenchu2/level/background.rs`.
These corroborate the JP table base, 24-map count,
twenty-byte settings stride, distance/flags and sky/backdrop/rotation roles.
The parser's bounds/distance validation and higher-level renderer behavior are
not imported. T1 `../tenchu-decomp` at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, `src/main.exe/WORLD.C`, provides
stage-loading comparison context only; its stage configuration and model archive
layout do not establish a T2 table identity. No T1 implementation is copied.

`tools/check_map_data.py` independently links the table with each actual consumer
in the existing source arena. Every compiled data payload must equal all 980
retail bytes. Source execution rejects CPU reads from the retail table addresses;
a deliberately executed load verifies the rejection hook for every source machine.
No failed comparison is masked or rewritten. The existing fixtures retain their
original table locations as expected-state storage, while independent consumers
can only read the separately linked C data. All relocated bytes and both guards
are checked after every returning call. Memory-read observations verify that all
65 authored rows are consumed by independently linked code.

The checker reuses the existing scalar expectations, owned buffers, ABI checks,
resource/heap/model fixtures, SDK trig/length/rotation code and bounded GTE model.
Existing draw cases accept an optional complete settings payload; loading cases
accept a distance with their unchanged 22000 default. Their previous synthetic
cases and live-callback behavior remain available and pass unchanged.

All 360 resource cases cover 24 maps, resident selections, normal/alternate sky
archives and complete TIM upload/free boundaries. All 960 drawing cases cover
both color rows, pitch threshold neighbors, even/odd sky updates, layout modes,
color effects, model rejection and flags. Another 384 visibility cases exercise
all eight windows, cardinal/diagonal/sector-edge views, campaign/story focus and
map-four vertical boundaries. Actual nearby marking and distance/trigonometry
execute; the final projection predicate is supplied.
The threshold samples are checked through the actual SDK approximations: vertical
deltas -3570/-3580 with horizontal delta 10000 produce pitches 223/224; view
directions (6600,16000)/(6626,16000) and (-6626,16000)/(-6650,16000) cross sectors
3/4 and 3/2. Merely adjacent floating-point angles are not assumed to cross a
quantized SDK boundary.

All 144 mission-loading and 210 story-loading cases exercise authored background
flags, map-specific rotations, resident reuse, layout/cache resets, region
selection, all nine overrides and their adjacent resource values. The special
depth additions are preserved. File contents/acquisition, loader allocation and
object initialization remain supplied. These loader cases also supply animation
setup so it is verified separately from the resource/cache expectation.

Another 144 streaming cases cover authored retention flags, camera displacement,
pending cells and the all-loaded early return. All 24 rows run the actual animation
initializer; the thirteen enabled pairs use real pool allocation and carry through 1,664
actual texture/palette update calls and SDK move-packet generation. Full payload,
phase/counter, packet and owned-state expectations agree. Final GPU submissions,
model drawing, view publication and device boundaries retain the existing hooks.
These are source/CPU checks, not physical-disc, rendered-map or ordinary-play
evidence. The complete drawing/story-loading drafts remain outside exact C.

Regressions pass 120 model setup/rebase, two reset, 144 release, 109 cache and
96 animation cases plus 100 ticks; 444 resource, 30 mission-load, 80 story-load,
352 draw/four cleanup and 213 culling cases; and 171 streaming cases, fourteen
file-lifecycle ticks and three XA handoffs. The increment adds one data unit /
980 bytes, with no increase to matching text/function, assembly or ordinary-play
coverage. Generated wrappers, compiler output, disassembly, images and fixture
outputs remain ignored.
Required check-all passes all thirteen images; test passes 34 tool tests and
258-file Python lint/format. No binary, asset or generated output enters Git.


## Matching shared model-color effects (2026-11-25)

At local `d3ac6cb`, src/game.exe/model_color_effect.c owns the exact 260-byte
main implementation; nonmatching/trial.exe/model_color_effect.c holds the complete
264-byte trial draft. These existing T2 bodies, their original instructions and
verified data references supply src/shared/model_color_effect.inc. The per-image
wrappers select the main clamp or trial wrap behavior. No new sibling code,
debug symbols, assets or decompiler output are imported. The existing model/SDK
and read-only sibling provenance recorded above remains applicable.

An indexed loop with a separate first-bank store and reload before the second
bank write matches all trial bytes at 800182e4..800183ec. The same shared source
keeps main 80017d34..80017e38 exact. This supersedes the earlier unresolved
four-word setup-order boundary; the original signed pointer comparison now comes
from ordinary indexed C under the unchanged GCC 2.8.1 profile. No register pin,
padding, instruction replacement or additional compiler flag is used.

The trial direct calls at 80042adc and 8004363c belong to the reviewed camera
freeze/underwater dispatcher; 80043674 belongs to InitCamera's initial reset.
Their main counterparts are 80060d44, 800619f4 and 80061a2c. Existing shared
camera source corroborates those decisions, without promoting its nonmatching
dispatchers. Trial tables/backup/mode remain at 80077270/800b7e20/80083ac0;
main remains at 80081544/800c26a8/8008e4e0. CurrentModelColors is retained.

The existing model checkers now execute the matching effect independently in
both images. Their carried fixture builds expectations by editing separate RGB
bytes, using arithmetic modulo/clamping rather than the C packed-word expression.
Each image passes 24 consecutive requests over all 256 initial blue values,
unequal banks, varied red/green/high bytes, repeated/full-width signed modes,
successive enables and restoration of the latest backup. All tables, backups,
mode guards and current-bank pointer are checked after each call. The main suite
also passes thirteen color, eighteen coordinate and sixteen construction/release
cases; trial passes 357 total cases/operations with returning ABI checks and all
234 exact C executable units plus its assembly unit independently linked.
The separate 292-byte color-table initializer remains a draft against 308 bytes.
Broader trial projection/submission boundaries are unchanged; these are CPU/source
checks, not GPU output, camera integration or ordinary-play proof.

Required check-all passes all thirteen images; test passes 34 tool tests and
258-file Python lint/format. Only one new trial C body / 264 bytes / one unit is
added to exact coverage. Main, data, assembly and ordinary-play totals are unchanged.
Ignored probe/build/check logs are in .build/fragment-match-20261125.


## Shared trial status, standing/crouching and item entry (2026-11-25)

At local `d8b47c8`, the existing exact src/game.exe/actor_control_status.c,
actor_stealth.c, actor_item_start.c, actor_normal.c, actor_ready.c and
actor_crouch.c provide candidate T2 implementations. Their code now lives in
the corresponding src/shared/*.inc files, with per-image wrappers selecting
TRIAL_ACTOR_CONTROLS. The full trial instruction spans, GP accesses, calls and
switch tables establish the trial differences; this is not a symbol transfer
or a match based solely on function shape.

| Trial function | Reviewed span | Text bytes | Switch table |
| --- | --- | ---: | --- |
| UpdateCurrentActorStatus | 80020178..8002050c | 916 | — |
| IsActorStealthVulnerable | 8002050c..80020578 | 108 | — |
| StartCurrentActorItem | 8002368c..800238a0 | 532 | — |
| ControlCurrentActorNormal | 800238a0..80023e58 | 1464 | 800122c0 / 20 bytes |
| ControlCurrentActorReady | 80023e58..800248b0 | 2648 | 800122d8 / 132 bytes |
| ControlCurrentActorCrouch | 800248b0..80024ea4 | 1524 | 80012360 / 132 bytes |

ActorStateHandlers at 8007922c begins with the normal/ready/crouch pointers,
followed by the separately reviewed wall and ledge handlers. The actual dispatcher
at 8001f2ac calls this table. Actor-region status calls are at
800238ac/80023e64/80029af8; stealth calls at 80020ac4/800216c0/8002311c;
item-initiation calls at 80023ddc/800247f0/80024e2c. The status routine binds
DamageDeathMusicPath at 80012228, DeathMusicTracks at 80076df0 (the existing
trial mission-music table) and ShowActorHealth at 800453cc. These bindings do not
claim new ownership of the path/table or the health-display implementation.

Read-only predecessor context was checked in ../tenchu-decomp at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`: src/main.exe/MOTION.C::ActNORMAL
and ActSQUAT, src/trial.exe/MOTION.C::ActNORMAL, and the HUMAN.C/ACTION.C actor/
motion declarations. T1's gesture, fidget, turning and crouch/backflip behavior
differs; its debug symbols establish no T2 original names or equivalence.
The existing main-controller provenance above remains applicable. PC fixture
context was rechecked read-only at `c3bbf1f12635002f6675aaee298b5d48813cbf2e` in
../tenchu-shinobi-gaisen-pc/private/tenchu2-campaign-20261108/standing-oracle.py
and crouch-oracle.py. Existing local check_actor_standing.py,
check_actor_crouch.py, check_actor_item_start.py and check_actor_damage.py supply
the regression conventions; no private outputs or port architecture are imported.
The README workflow context in ../tenchu-decomp-glitch-research at
`05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511` and ../tenchu-viewer at
`677cdc1f37710eec17b0479e7714dc3be09f2003` was consulted read-only; neither
provides new T2 controller code or runtime evidence for this increment.

Trial's status death path omits the campaign streaming guard. Its stealth test
excludes only kind families 00/10/60 before testing signed health and weapon flags;
E0/F0 remain eligible. Item entry retains concealment/fresh-press gates and moving
overlays for 4/5, but the stationary switch accepts only 0/4/5/12. Other successful
consumptions refund the active item's byte and return, including item 20 without
the campaign rejection sound. Normal and ready omit campaign hidden triggers and
map-six/eight random footsteps. Ready retains kind-two action-701 cancellation
but omits the kind-zero sequence-94 restriction. Crouch lacks the corpse-loot
branch and steep-slope stop, retaining its forward terrain probe and current-node
water check. The trial ready recovery label is placed after the carrying gate;
recovery still executes on the guard-release and carrying fallthrough paths.

The ordinary pinned compiler profile produces all six exact bodies and their
three tables. Existing main code remains exact, with no artificial locals, frame
padding, fixed registers or instruction edits. The increment adds six functions,
six executable C units, 7,192 text bytes and 284 read-only bytes, with no draft
promotion or change to handwritten/data-only ownership.

tools/check_trial_actor_controls.py independently links all 240 trial C units and
the existing assembly unit. Its 7,793 cases comprise 2,048 stealth, 2,225 status,
928 item, fourteen command, 840 turning, 534 standing priority/early-return,
439 contact/footstep, 144 ready-state and 621 crouch-state cases. It executes real
RNG, command consumption, velocity math, recovery, item consumption and action
wrappers. Scalar expectations include signed-short overflow, zero/negative status
returns, half-turn truncation, full-width backward turns, input priority, exact
temporary ledge context/restoration, unsupported-item refunds, motion failure,
water-edge inequality and root-position/rotation writes. Whole owned buffers,
ordered boundary arguments, RNG seeds/calls, guards and returning ABI are compared.

Three sequences carry 195 actual state-dispatch ticks through the retail table
and independently compiled controllers, with actual pad history, state selection,
recovery and velocity updates. Each concludes with actual item initiation,
consumption and action-state change. Motion selection/timing, posed roots and
collision-free positions are supplied; terrain/ledge, attack/jump/carry requests,
sound/rumble/XA and other presentation remain explicit boundaries. These checks
do not establish ordinary play, rendering, physical terrain or complete actor
simulation. The existing trial actor suite also passes all 892 cases.

Main regressions pass 1,175 standing, 2,435 status, 1,283 crouch, 312 carry,
441 wall-entry, 140 vector/pickup, 3,072 consumption/refund, 1,764 item-entry,
2,048 stealth and 408 damage cases. Required check-all passes all thirteen images;
test passes 34 tool tests and 259-file Python lint/format. Probe/disassembly/build
outputs are ignored under .build/trial-actor-controls-20261125; no game assets,
binaries, captured RAM or generated output enter the commit.


## Shared trial swimming, transitions, item actions and death (2026-11-25)

At local `1d14486`, the exact main sources actor_swimming.c, actor_transitions.c,
actor_item.c and actor_death.c supply candidates for the remaining trial actor
handlers. Full trial instructions, jump tables, data references and callers
establish each difference. The source is factored into corresponding
src/shared/*.inc implementations with explicit TRIAL_ACTOR_CONTROLS branches;
the four existing main implementations remain exact. Descriptive names do not
assert T2 debug symbols.

| Function | Trial span | Text bytes | Read-only table |
| --- | --- | ---: | --- |
| ControlCurrentActorSwimming | 80026048..80027c0c | 7108 | 800124e8 / 224 |
| ControlCurrentActorTransitions | 80028244..80028c28 | 2532 | 800125c8 / 64 |
| ControlCurrentActorItem | 80028c28..80029804 | 3036 | 80012608 / 40 |
| ControlCurrentActorDeath | 8002b690..8002c554 | 3780 | 80012728 / 92 |
| AlignCurrentActorToFloor | 8002c554..8002c55c | 8 | — |
| UseActorHealingPotion | 80040540..80040548 | 8 | — |
| UseActorAntidote | 80040548..80040550 | 8 | — |
| UseActorHealingRice | 80040550..80040558 | 8 | — |
| RestoreActorBreath | 80040558..80040560 | 8 | — |
| PlaceActorMine | 80040570..80040578 | 8 | — |

The four controllers occupy ActorStateHandlers indices 5, 7, 8 and 11 in the
table at 8007922c. Floor alignment is an actual empty retail entry; the other
five small entries return zero. Their presence is corroborated by the retained
controller calls: floor at 80028630/8002b93c/8002c50c, medicine at
800295e0/800295f0/80029608, breath at 80027b50 and mine at 800294c4.
These are recovered disabled trial behaviors, not supplied production stubs.

The new bindings follow the actual loads: PreviousCameraMode 800842c0,
SwimProbeCorners 80079288, CorpseProbeCorners 80079298,
TerrainEscapeDirections 800792c8, CurrentStealthEvent 80083dc4 and
DamageFocusActor 80083dc8. The corner arrays remain distinct despite equal
contents. GameDifficulty 800d995e agrees with the existing trial/datamng binding;
WeaponMotionFrames 800d89d0 belongs to that loaded module. SpawnActorHealing at
80033100 is a verified callee binding only, with no added body ownership.
None of these data references adds initialized-data coverage in this increment.

The read-only T1 comparison remains ../tenchu-decomp at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, src/main.exe/MOTION.C::ActSWIM,
turn_swimmer, ActSTATE, ActITEM and ActDEAD. Its action/state layout and control
rules differ; original symbol identity is not transferred. The established
main-source provenance above remains applicable. The existing PC reference at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e` was consulted read-only, including
private/tenchu2-campaign-20261108/swimming-oracle.py; local check_actor_swimming.py,
check_actor_transitions.py, check_actor_item.py and check_actor_death.py retain
the recorded scalar/oracle conventions. No port architecture, private records
or decompiler output is imported. The earlier read-only workflow context in
../tenchu-decomp-glitch-research (`05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511`)
and ../tenchu-viewer (`677cdc1f37710eec17b0479e7714dc3be09f2003`) remains
unchanged; neither contributes new T2 source or ordinary-play evidence here.

Swimming's additional idle/backward branch probes two banks 750 units away at
yaw +2048 +/-64, rejecting down input for either zero material or height below
the live actor Y. Null nodes retain material -1. The later dive/exit probes
extend the mask but do not recompute the escape vector, preserving the initial
50-unit displacement even when the added mask changes. Ordinary scalar C matches
the original 80-byte frame and all 7,108 bytes without padding or register tricks.

Transitions add the kind 0x11 alternative to the ten-point fall deduction while
retaining the prior speed/death/difficulty gates. The floor call remains but does
nothing. Item control omits main cases 5/7/10..14; its retained medicine and mine
calls execute the disabled entries, while aim/cancel/grapple and rice/caltrop
branches remain. Death removes campaign blood emissions/pools, retains the
kind-dependent initial RNG call even on map twelve, and invokes DropActorTrialItems
after both ordinary and stealth completion. Both calls naturally share the retail
tail when compiled; adding only the ordinary-death call was insufficient and was
not adopted. The unchanged GCC 2.8.1 profile emits every final text/table byte.

tools/check_trial_actor_states.py independently links all 247 trial C executable
units and the existing assembly unit. Its 3,107 cases comprise 24 disabled-entry,
564 shoreline, 484 other swimming, 419 transition, 400 item and 1,216 death cases.
The checker executes actual RNG, velocity/SDK math, recovery, action wrappers,
collision registration, disabled helpers and trial carrier clearing. Owned
buffers, ordered boundary calls, seeds, guards and returning ABI agree. Caller
stack storage receives identical initial bytes where a VECTOR producer leaves
its pad untouched; the resulting copied pad is compared, not ignored.

The shared control fixture now installs supplied boundaries at relocated entries
as well as retail addresses. The independently compiled trial pickup unit calls
its own DropHeldActorItem directly; the death test caught that path bypassing the
retail-address-only hook. The correction keeps the external contract identical
across all three machines. The existing 7,793 controller cases / 195 dispatch
ticks retain their passes.

Five sequences carry 320 real actor-state dispatch ticks. Two death sequences
remove the supplied drop boundary, allocate eight real items, clear all carrier
slots and run 128 real item-dispatch ticks through the original handler table.
Actual pool, drop construction, collision ownership and pickup movement execute;
the eight pickups naturally switch from thrown to landed handlers. Full pool
records/list/free cursor, actor/collision state and 472 supplied drawing calls
agree after each tick. Terrain, posed roots/coordinate publication, motion
selection/timing, equipment, external attack/jump requests and presentation remain
supplied. This is CPU/source integration evidence, not rendered, navigated or
ordinary gameplay.

Main regressions pass 4,686 swimming, 1,661 transition/floor, 2,564 item and 1,332
death cases, plus 28 stealth sequences / 3,359 frames / 196 cues and 84 skip/marker
checks. Required check-all passes all thirteen images; test passes 34 tool tests
and 260-file Python lint/format. Ten functions / 16,504 text bytes / seven units
and 420 read-only bytes are added; data-only, handwritten and ordinary-play totals
are unchanged. Generated probes, listings and build output remain ignored under
.build/trial-actor-states-20261125. No assets, game binaries or captured RAM enter
the commit.

## Shared trial attack entry, attack playback and hurt drafts (2026-11-25)

At local `dbfd0ce`, nonmatching/game.exe/actor_attack_start.c, actor_attack.c and
actor_hurt.c provide complete main-image candidates. Reviewed trial instructions,
callers, data and independently executed source establish the trial variants.
They now live in src/shared/actor_attack_start.inc, actor_attack.inc and
actor_hurt.inc, with per-image nonmatching wrappers. Names remain descriptive
recoveries; no T2 debug symbols are asserted.

| Function | Trial span | Retail text | Read-only table | Remaining match difference |
| --- | --- | ---: | --- | --- |
| StartCurrentActorAttack | 800230c8..8002368c | 1476 | — | Eight A0/V1 words in event lookup |
| ControlCurrentActorAttack | 80029804..8002ad28 | 5412 | 80012630 / 92 | 5404-byte C; frame/register/layout differences |
| ControlCurrentActorHurt | 8002ad28..8002b690 | 2408 | 80012690 / 152 | Two independent shifts reversed |

The actor table at 8007922c points to attack/hurt in slots nine/ten. Both extents
end immediately before already reviewed neighboring functions. The existing
StartCurrentActorAttack binding at 800230c8 is corroborated by normal/ready and
other control callers. Full source recovery adds three reviewed boundaries /
9,296 retail text bytes, with no exact-C or read-only-data coverage increase.

Hurt's first-frame knockback path calls GetMoveSpeed at 8002b074 followed by
DropActorTrialItems at 8002b084. The carrier helper and retained item constructor
are already verified C. The later airborne blood branch begins directly with the
motion-frame load at 8002b184, without main's map-twelve guard. The difficulty-one
landing alert at 8002b284 calls 800ce000, matching AlertActorDamage's existing
trial/datamng module binding and 76-byte source. No behavior is inferred from
matching names alone.

The starter's 80023130..80023148 instructions reject target families E0/F0 and
70 before the shared status/action gates. Trial lacks main's entire kind-two style
adjustment block. Table address formation at 80023334..80023358 identifies
StealthEventTables at 800d897c, the 21-pointer trial/datamng table immediately
before WeaponMotionFrames at 800d89d0. All pointers lie in the hash-checked module;
the first script pointers of its three rows are 800d876c, 800d886c and 800d8894.
The seven paired action rows at 8007926c are (926,b16), (924,b14), (925,b15),
(920,b10), (921,b11), (922,b12),
(923,b13). The 800233e4..80023410 copy identifies the separate 16-byte
StealthAttackOrigin at 800b8760; 80023420..80023444 identifies StoryDamage at
80083e54. These are bindings, not recovered initialized-data units.

Trial attack's arrow release at 80029f38..80029f64 calls voice, posed hand point
and SpawnArrow directly. Main's campaign map/kind/fire-arrow RNG branch is absent.
The remaining attack behavior follows the reviewed main candidate, with trial
callee/data addresses and GP 80083a44. Compiled main sizes remain 1596/5584/2412,
compared with retail 1596/5592/2412. Trial emits 1476/5404/2408 versus retail
1476/5412/2408. Main and trial retain the same eight-word starter lookup allocation,
attack range folding/constant hoisting/96-versus-88-byte frame, and hurt's two
swapped independent shifts. Trial hurt's table is exact; attack's table still
contains nonmatching internal code addresses. No padding, fixed registers,
assembly replacement or alternative compiler flags are introduced.

Read-only T1 context remains ../tenchu-decomp at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, src/main.exe/MOTION.C::ActATTACK and
ActDAMAGE. Its recoil and attack patterns are useful comparisons, but its action
layout, equipment and knockback/death behavior differ. The existing main-draft
provenance above remains applicable. The PC reference is read-only at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`; the saved
private/tenchu2-campaign-20261108/hurt-oracle.py and local main checkers document
the prior boundaries and edge conventions. No PC state architecture or generated
exports are imported. ../tenchu-decomp-glitch-research README.md at
`05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511` retains the ordinary BizHawk workflow;
../tenchu-viewer README.md at `677cdc1f37710eec17b0479e7714dc3be09f2003` distinguishes
static equipment/clip previews from live combat/collision observations. Neither
provides new T2 source or ordinary-play evidence for this increment.

tools/check_trial_actor_combat.py runs the retail image, exact rebuilt image, and
all 247 independently linked trial C units plus one assembly unit and the three
drafts in a separate source arena. The 5,308 owned cases comprise 1152 normal
entry, 920 stealth entry, 1671 hurt, 417 knockback, 461 combo/steering/loop,
190 projectile/grip, 32 collision/trail, 33 entry/callback and 432 paired-stealth
playback cases. Complete returns, owned actor/model/clip/position/statistics/auxiliary
and collision buffers, ordered boundary calls, RNG and returning ABI are compared.
Owned buffers carry guard bytes. Transient stack VECTOR arguments compare their
consumed components, including the arrow pad, rather than different frame addresses.

Specific checks cover all 256 target kinds, retained E0/F0 rejection at the caller,
kind-two map-twelve styles, exact angular thresholds, all three event-table rows,
zero-effect skipping and detection/score arithmetic. Hurt covers unclamped recoil,
signed wait and timer wrap, first-frame drops, map-twelve blood RNG and landing
thresholds. Attack checks direction/combo priority, arrow/gun/kunai and grip frames,
actual collision iteration and disabled flags, wrapped midpoint arithmetic,
unchecked fifth-slot trail writes, byte-wrapped table indices, narrowed status
replies and entry-cached weapons across callbacks. Stealth abort/completion tests
execute real root commitment using the supplied posed point; they do not bypass
an internal combat or completion phase.

The carried sequence executes 64 actual actor dispatch ticks and 64 actual item
dispatch ticks. Four real pool allocations occur once on first-frame knockback;
landing/downed/death continue, carriers remain cleared, pickups reach handler 24,
and 256 supplied DrawItem calls agree. Actual action wrappers, recovery, RNG,
SDK arithmetic, collision iteration/registration, carrier clearing, item pool,
constructor and pickup motion run. Motion selection/advancement, terrain and
posed coordinates, equipment, effect/projectile construction and presentation
remain supplied boundaries. This is CPU/source integration evidence, not ordinary
play, physical navigation or rendering. The existing trial AI combat checker is
unchanged.

Main regressions pass 3215 hurt, 1309 attack, eighteen distance, 3072 normal entry
and 655 paired-stealth-start cases, preserving those checkers' documented supplied
and internal sequence boundaries. Required check-all passes all thirteen images;
test passes 34 tool tests and 261-file Python lint/format. Probe listings and
compiler output remain ignored under .build/trial-combat-20261125. No game assets,
binaries, captured RAM or generated
outputs enter the commit. Exact-C, data-only, handwritten and ordinary-play totals
are unchanged; trial's partial census grows to 382 entries, including 33 drafts.

## Trial damage resolver, ledge entry and resurrection binding (2026-11-25)

The JP trial image hash remains pinned in config/images.json. The main candidate
is src/game.exe/actor_damage.c at this repository's `7bd80c4`, now shared through
src/shared/actor_damage.inc with explicit TRIAL_ACTOR_CONTROLS variants. Trial
ControlCurrentActorDamage is bounded by 800206e4..80022044, including its complete
return and the following reviewed falling entry. The caller at 8001f2ec verifies
the existing current-actor ABI. All 6,496 text bytes and the thirty-word hit table
at 80012248 match with the pinned compiler and verified trial GP/call/data bindings.
Main remains exact at 800202bc..80021de8 with its table at 800122b4.

Trial's 80020a6c..80020a84 grenade branch contains no campaign map-19 inventory
logic. The melee gate at 80021074..80021094 rejects kind 0x11 when its attacker is
the player. The subsequent short-delta subdivision and local point construction
remain in retail despite the absence of TraceTerrainRay; the candidate preserves
them. The guard path lacks main's save-bit life-drain block. At 800216d8..800216fc,
kind 0x11 triples the already-scaled short damage; main's early-map reduction is
absent. Save equipment flags are still read at 800107be. The death path at
80021f20..80021f50 lacks the campaign streaming guard and proceeds directly to
the blood gate without main's map-twelve suppression.

Both inventory-20 revival branches converge on the call at 80021aac to 80040648.
That entry is exactly JR RA / MOVE V0,ZERO, ending before the next independent
entry at 80040650. src/trial.exe/actor_resurrect.c recovers this original disabled
behavior. A dry-land revival consumes the item but leaves health zero; the water
branch calls the already recovered empty SpawnActorHealing and then restores
maximum health. These are original entries and callers, not replacement stubs.

Trial ControlCurrentActorLedge spans 800221b8..80022828, with calls at 800220b4,
80023b30, 8002413c and 80025dc4/80025e38/80025e88/80025eb8. Its candidate was
nonmatching/game.exe/actor_ledge_entry.c at `7bd80c4`; the trial body now matches
all 1,648 bytes in src/trial.exe/actor_ledge_entry.c. Cardinal snapping is explicit
at 800222e4..800222f0. The fan accepts zero or 0x400 material categories at
800223f8..80022408 and reads TerrainLedgeTransitions at 8007925c (sixteen verified
bytes). This is a symbol binding, not additional initialized-data ownership.
There is no diagonal retry, rectangle rescue, redundant middle-floor gate or
campaign story unlock. Centre orientation still uses material bits 14..15,
separately from the transition lookup's bits 12..13.

An existing hang initializes a real TerrainProbe at sp+16, calls GetTerrainEffect
at 8002257c and only afterward applies height/material/transition eligibility.
The short result selects return two or one. This explains trial's used sixteen-byte
local extent; main's unmatched frame remains a separate open problem. A new grab's
farther sample at 8002270c..80022740 uses twice the last offset, rejects missing or
lower surfaces, and retains the earlier floor for final actor Y. The ordinary
profile reproduces the full 112-byte frame and all instructions without padding
or compiler-specific scaffolding.

Read-only naming/behavior context remains ../tenchu-decomp at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`, src/main.exe/MOTION.C::DamageControl
and HangCheck. T1 layouts and actions differ; the existing main-T2 provenance above
continues to apply. ../tenchu-shinobi-gaisen-pc at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
crates/tenchu-core/src/tenchu2/control/damage.rs and the existing private
private/tenchu2-campaign-20261108/{damage,ledge}-oracle.py provide prior context.
No Rust architecture, optional gameplay modifiers or generated exports are imported.
The new checker reuses this repository's reviewed actor/combat fixture layouts.
../tenchu-decomp-glitch-research README.md at
`05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511` retains the ordinary BizHawk workflow;
../tenchu-viewer README.md at `677cdc1f37710eec17b0479e7714dc3be09f2003` distinguishes
static preview equipment/collision from live observations. No sibling is modified.

tools/check_trial_damage_ledge.py independently links all 250 exact trial C units,
one assembly unit and the existing hurt draft. It passes 5,348 owned cases:
608 gates/kinds, 588 object hits/item timing, 868 melee scaling/guards, 474
revival/death/status, 2,468 ledge material/fan/search, 324 existing hangs and eighteen
carried actual trap checks. It compares full guarded buffers, globals, ordered
calls, RNG and returning ABI across retail, rebuilt and independent source.
All 256 kind bytes, signed skills, NPC/player identities, armor and damage powers,
parry thresholds and failed selection, map exceptions, revival depletion and
status/death precedence are covered. Ledge checks separate transition and
orientation bits, use distinct node records, and cover signed widths/yaws,
first/last search steps, missing/farther heights and narrowed effect returns.

The carried lethal-hit sequence executes actual damage, hurt/death dispatch,
trial carrier clearing, pool allocation, collision registration, item dispatch
and pickup motion through 64 actor ticks, 64 item ticks, four drops and 256 supplied
draws. The trap sequences use actual GetTerrainEffect and retain activation across
three checks, including arrow activation before a failing reach check. Terrain
samples, posed coordinates, motion selection/timing, equipment, effect/projectile
construction and final presentation are supplied. CPU integration evidence does
not add ordinary-play, physical navigation or rendering coverage.

Main regressions pass 408 owned damage and 2,048 stealth cases. Required check-all
passes all thirteen images; test passes 34 tool tests and 262-file Python lint/format.
The increment adds three exact image-local C bodies / 8,152 text bytes / three
units and 120 read-only bytes. Global exact C is 943 / 496,716 / 707; trial is
351 / 166,360 / 250, with 385 reviewed boundaries in its still-partial census.
Main's 34 drafts, trial's 33 drafts, initialized-data-only ownership and handwritten
coverage remain separate. All generated probes/listings remain ignored under
.build/trial-damage-20261125 and .build/match; no assets or binary outputs are committed.

## Trial physics boundary and actor activation variants (2026-11-25)

The original trial image remains hash-pinned in config/images.json. The prior
ignored listing .build/trial-damage-20261125/physics.s covered two functions:
UpdateCurrentActorPhysics at 8001d4dc..8001e674 (4,504 bytes) and
UpdateActorActivation at 8001e674..8001ef98 (2,340). The physics return at
8001e66c and its stack-restoring delay slot at 8001e670 precede activation's
separate 368-byte frame. SetActorCollision starts at 8001ef98. The merged span
was an investigation assumption, never a matching-coverage unit. The reviewed
trial TSV now records both bodies separately.

Candidates were nonmatching/game.exe/actor_physics.c and
src/game.exe/actor_activation.c at this repository's `90b6ca0`. They now share
src/shared/actor_physics.inc and actor_activation.inc through explicit main/trial
wrappers. Existing verified trial calls, globals and GP bindings are reused.
DeathMusicPath at 8001220c is verified from the physics death path at 8001d6e4;
it is distinct from DamageDeathMusicPath at 80012228. This binds original string
data without claiming additional C data ownership.

Trial physics removes main's action-0x702 fatal-fall special and directly handles
material category 0x400. It narrows the terrain-effect return to a short, drops
trial carriers after hazard death and lacks the campaign streaming guard on
player XA death music. That retained effect result also suppresses wall sliding
at 19 when health or clearance prevents death. Missing-floor recovery uses
escape-vector components times sixteen, while stationary wall nudges use sixty-four;
main uses sixty-four and 256 respectively. The additional player low probe is
restricted to actions 0, 0x100 and 0x200..0x204, with Y minus 490 and short width
plus thirty. It clears horizontal velocity without setting the usual blocked flag.
All water/gravity/step and ordered weapon/body/prop branches are retained.

With the pinned ordinary profile and eight verified current-actor/water GP
imports, main emits 4,416 bytes and trial 4,504. Both retain 44 differing words:
32 stack/frame references and twelve scheduling/register differences around
wall turning, iterator narrowing and prop-top calculation. The draft frame is
80 bytes versus retail's 104. This is complete readable, behavior-checked source,
not exact-C coverage; no dummy storage or forced registers were added.

Activation matches all 2,340 trial bytes with ActiveActorLimit and ActorCount
as GP imports, while main's 2,092 bytes remain exact. The trial body reads
CameraActor->state before selecting its corpse-majority or low-active-count
policy. Its kind-family 0x10 retirement exemption, 6,000-unit threshold and
ActorCount-below-twelve resume exception are instruction-verified. Larger
populations use the captured active count and increment it only on eligible
view-band resumes; retirement does not replenish it. The stable camera eye copy,
live heading/callback reads, unstable corpse/living partition and full home copies
remain the main algorithm's verified semantics.

Read-only context: ../tenchu-decomp at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
src/main.exe/HUMAN.C::DefaultActionHumanoid and
src/main.exe/WORLD.C::ActivateHumans; ../tenchu-shinobi-gaisen-pc at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
crates/tenchu-core/src/tenchu2/physics.rs and world/activation.rs. Their names and
related behavior are context only; T2 trial's own instructions establish its
boundaries, constants and policies. PC options and world architecture are not
imported. The existing main-T2 physics/activation provenance above continues to
apply. ../tenchu-decomp-glitch-research README.md at
`05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511` retains the ordinary BizHawk workflow
as the runtime evidence path.
../tenchu-viewer README.md at `677cdc1f37710eec17b0479e7714dc3be09f2003`
distinguishes static preview from live observations. No sibling is modified.

tools/check_trial_physics.py reuses the reviewed trial actor/damage/terrain/item
fixtures, independently linking all 251 exact C units, the assembly compactor
and the physics/hurt drafts. It passes 1,161 cases (282 recovery/low probe,
416 water/hazards/falling and 463 ordered contacts), including signed narrowing,
effect suppression independent of death, missing floors and collision order.
Three carried sequences execute 161 physics calls with actual height/probe code;
the lethal-hit sequence includes 64 actor and 64 item ticks, four real drops and
256 supplied draws through landed pickup handlers. Its authored eight-frame clip
duration matches the supplied timeline used by hurt's half-duration launch arc.
Contact generation, poses, motion selection/timing, equipment and presentation
remain supplied. Full guarded memory, globals, ordered calls, RNG and returning
ABI agree across retail, rebuilt and independent source.

tools/check_trial_activation.py reuses the main fixture's authored actor rows,
with trial-local symbols and boundary hooks. It passes 1,512 cases: 108 budget/
cadence, 1,088 trial policy, 286 ranges/headings, 21 home/live callbacks and nine
actual collision-body lifecycle steps. Exact threshold tests supply distance/
heading returns; other groups execute original math (the approximate square
root maps an axis displacement of 6,001 to distance 5,992). Real collision
allocation/removal/reactivation retains owner pointers, flags and living/corpse
dimensions. Action selection, equipment and pose calls remain supplied.

Main regressions retain 331 physics cases, 457 activation cases and nine actual
body lifecycle steps. Required check-all passes all thirteen images; test passes
34 tool tests and 264-file Python lint/format. This increment adds one exact
image-local C function / 2,340 text bytes and one complete nonmatching trial draft.
Global exact C is 944 / 499,056 / 708 units; trial is 352 / 168,700 / 251 with
387 reviewed entries in its partial census. Data-only, handwritten and ordinary-
play coverage are unchanged. Probes, compiled outputs and logs remain ignored
under .build/trial-physics-20261125 and .build/match.

## Exact main/trial hurt controller promotion (2026-11-25)

The reviewed shared candidate at this repository's `fa468ff` is now exact in both
images: ControlCurrentActorHurt at GAME.EXE 8002ba28..8002c394 (2,412 text bytes)
and TRIAL.EXE 8002ad28..8002b690 (2,408). Each image contributes its 38-entry,
152-byte switch table, at 8001276c and 80012690 respectively. Hash-checked
standalone comparisons and full-image builds verify both code and tables.
The wrappers are now src/game.exe/actor_hurt.c and src/trial.exe/actor_hurt.c;
src/shared/actor_hurt.inc retains the verified trial carrier-drop and map-twelve
blood differences.

The last two independent shifts at main 8002c130/8002c134 and trial
8002b42c/8002b430 are resolved with an ordinary conditional downed-delay value
and a loop-less-than-delay comparison. Short narrowing, health-loss truncation
toward zero, sleep's fixed -60 delay, zero delay for kind families E0/F0, timer
wrap, negative-frame early return and death-callback ordering are unchanged.
The retained expression reproduces the original 40-byte frame and every
instruction under the pinned compiler profile. No forced registers, dummy
storage, instruction substitutions or profile exceptions are involved.

Read-only context was rechecked in ../tenchu-decomp at
`78c1d9725eb5bd7da87b974ab87a3395f36619d8`,
src/main.exe/MOTION.C::ActDAMAGE, and ../tenchu-shinobi-gaisen-pc at
`c3bbf1f12635002f6675aaee298b5d48813cbf2e`,
crates/tenchu-core/src/tenchu2/control/hurt.rs. The T1 controller differs in
duration/landing behavior and does not provide T2 symbols. PC's signed recovery
delay supplies comparison context, not imported state architecture. The earlier
main/trial instruction and caller evidence above remains authoritative.
../tenchu-decomp-glitch-research README.md at
`05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511` retains the ordinary BizHawk workflow;
../tenchu-viewer README.md at `677cdc1f37710eec17b0479e7714dc3be09f2003` keeps
static preview distinct from live observations. No sibling was modified.

tools/check_actor_hurt.py now compares retail, rebuilt and independently linked
exact C/table explicitly, checking every machine's complete guarded state and
ordered calls. It passes 3,215 owned cases plus all 50,800 existing records across
127 kinds in ../tenchu-shinobi-gaisen-pc/private/tenchu2-campaign-20261108/
jp-hurt-oracle.jsonl. The associated hurt-oracle.py and motion/library fixtures
remain private evidence outside the recorded PC revision. Movement, motion
selection/recovery, RNG and arithmetic execute; root commitment, spline updates,
posed points, presentation, equipment, alerts, floor alignment and death retain
the existing supplied boundaries.

Trial's independently linked matching set now includes hurt as a normal unit;
the combat, damage/ledge and physics checkers remove their duplicate draft
overrides. They pass 5,308, 5,348 and 1,161 cases respectively. Their three retained
hurt/lethal sequences each carry 64 actor and 64 item ticks, four actual drops
through landed handlers and 256 supplied draws. The physics checker also executes
161 physics calls with actual terrain height/probe code. This is CPU integration
with documented contact-generation, pose, motion-selection/timing, equipment
and presentation boundaries, not ordinary-play or rendering verification.

Required check-all passes all thirteen images; test passes 34 tool tests and
264-file Python lint/format. The promotion adds two exact image-local functions,
4,820 text bytes, two units and 304 read-only table bytes. Global exact C is
946 / 503,876 / 710; main is 481 / 276,296 / 361, trial 353 / 171,108 / 252.
Both now have 33 remaining complete drafts. Boundary census, data-only ownership,
handwritten and ordinary-play coverage are unchanged. Ignored comparison probes
and verification logs are in .build/main-controller-layout-20261125 and .build/match.

## Trial handwritten rendering and spline reuse (2026-11-25)

Starting from `2f9a908`, config/units.json binds five existing reviewed GAME sources
to their complete trial counterparts: src/game.exe/model_project_batch.s at
80018c3c / 560 bytes, model_project_software.s at 80018e6c / 636,
model_project_clamped.s at 800190e8 / 824, model_faces.s at 80019420 / 5,832 and
spline_evaluate.s at 8002ec4c / 204. Their semantic macro includes are unchanged.
Pinned assembler/linker comparisons match every byte with trial bindings. The
face extent includes its 56-byte mode table and ends exactly at LoadMotion,
8001aae8. All five remain explicitly kind=asm, separate from C and raw spans.

Trial DrawModelInstance calls the standard projector at 80018ac4/80018b68, the
software projector at 80018b28, the clamped projector at 80018b78, and face
submission at 80018b3c/80018b84. GetSpline calls the evaluator at 8001bc28.
The face entry at 80019468/8001946c loads 800ca848; GsSetWorkBase at 80066340 and
GsGetWorkBase at 80066350 store/load the same pointer. This independently verifies
the new SdkWorkBase binding. Trial SDK words 24080155 and 48c8e800 at
80066018/8006601c initialize ZSF3 to 341, supporting the reused AVSZ3 boundary.
Complete instruction identity, these actual callers and the target globals
establish reuse; similarity or a T1 name alone is not counted as proof.

Read-only references remain at:

- ../tenchu-decomp, 78c1d9725eb5bd7da87b974ab87a3395f36619d8:
  src/main.exe/eval_spline_gte_.c and docs/gte-policy.md corroborate the separately
  shifted end-tangent term and the historical handwritten GTE implementation.
  T2's own reviewed source, ABI and byte comparisons determine this recovery.
- ../tenchu-shinobi-gaisen-pc, c3bbf1f12635002f6675aaee298b5d48813cbf2e:
  crates/tenchu-assets/src/tenchu2/model.rs, especially the 28-byte face decoder,
  corroborates UV/page/palette/shade layout. Its exact -1 triangle sentinel is
  narrower than retail's signed negative fourth offset; retail remains decisive.
- ../tenchu-decomp-glitch-research, 05b3cf5a0d0f468f94cc44197bf6e79e8c9dd511,
  README.md: the existing ordinary-play BizHawk path remains the relevant workflow.
- ../tenchu-viewer, 677cdc1f37710eec17b0479e7714dc3be09f2003, README.md:
  standalone inspection and optional live BizHawk observation remain distinct
  from gameplay evidence. No viewer output is used to claim T2 renderer recovery.

tools/check_model_pipeline.py reuses the existing projection, face-packet and
spline scalar expectations, parameterizing their image bindings rather than
duplicating the algorithms. It checks retail, rebuilt and independently relocated
assembly, poisoning all five original spans in the independent case. Each image
passes 792 cases and the software depth-overflow trap: 133 software, 94 batched,
315 packet/ordering/subdivision, 98 carried projection/face and 152 spline cases.
Every returning call checks saved registers, GP and stack. All owned input/output
guards, full packet bytes including untouched fields, ordering words, GTE command
traces and work cursor are compared with the scalar expectations.

The carried cases project into both ordinary RAM and scratchpad and feed the
actual resulting records to triangle/quad packet construction. Seven valid modes
each retain packets and ordering chains through seven depth changes. The software
count+1 behavior, batch rounding/lookahead, clipping, subdivision, fog and signed
ordering bias remain intact. The fixture supplies H/RTPT results and implements
only the documented NCLIP/AVSZ3 and spline MVMVA operations. Invalid positive-count
mode-table overreads, matrix setup/draw dispatch, full GTE behavior, GPU output and
timing remain outside this new check. This is source/CPU integration evidence,
not a captured frame, ordinary play or complete renderer/runtime verification.

The existing trial independent-source loader also installs the spline COP2 hook
at the relocated evaluator. Trial regressions retain 1,905 engine, 357 model and
1,631 graphics cases, including the existing motion/pose, allocator, dispatch,
presentation and compaction sequences. Main motion retains 152 evaluator,
110 tangent/seek and 176 playback cases. Their previously documented supplied
boundaries remain unchanged.

This adds five handwritten image-local functions / 8,056 text-section bytes,
including 56 table bytes, and no C coverage. Main and trial each have six
handwritten functions / 8,164 bytes. Global exact C remains 946 functions /
503,876 text bytes / 710 units. Trial's partial census is now 392 entries:
353 exact C, 33 complete drafts and six handwritten functions. Data-only and
ordinary-play coverage are unchanged. Probes, linked images and logs stay ignored
under .build/trial-handwritten-20261125 and .build/match.
Required check-all passes all thirteen images; test passes 34 tool tests and
265-file Python lint/format.
