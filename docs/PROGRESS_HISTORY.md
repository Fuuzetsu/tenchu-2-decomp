# Historical progress notes

Snapshot of the detailed README before public publication on 2026-11-28.
Past runtime/fixture commands below are historical records, not current work or
completion requirements. See the root README and AGENTS.md for the current workflow.

# Tenchu 2 (Japan) decompilation

Work in progress toward readable C that rebuilds the Japanese PlayStation game
**Rittai Ninja Katsugeki: Tenchu 2 (SLPS-03040)** byte for byte.

The initial target is `TENCHU2/GAME.EXE`, followed by its loadable modules,
the menu, save/ending flow, editor/trial and boot executable. See [PLAN.md](../PLAN.md)
for actual coverage and unresolved work. Assembly-backed or raw-byte coverage
does not count as decompiled C.

The recovery target is **Tenchu-authored code**, as in `../tenchu-decomp`.
Sony PsyQ and other third-party library implementations are preserved dependencies,
not part of the game-code completion target. Existing verified SDK source remains,
but bulk SDK recovery is outside scope. The active goal, renewed on 2026-11-26,
is matching and humanisation of game/trial and all standalone game executables
and modules, with library implementations allowed to remain opaque.

Completion means humanised source that compiles to the original code and data
bytes across that scope. Game runtime tests, differential fixtures, emulation
and capture/replay are not part of the work or completion requirements, including
for drafts. Historical fixture results and commands below are retained as records;
they are not a verification queue. Build-tool tests/lint and byte comparisons
remain the checks used for implementation commits.

One hundred forty-six verified actor action codes now have names shared by movement,
AI, actor/item controls, camera and training consumers. Normal/ready movement
and crouching names connect their input handlers to 804 motion-registration
fields. Combat names cover combo branches, airborne attacks, guard recoil and
the seven attacker/victim stealth pairs, including another 537 registration
fields, alongside the earlier transition/item names. All eight jump actions now
connect selection, steering, wall rebound, water exit, camera, training and 91
registration fields. Guard, standing/crouching dodges and the crouching turn
connect another 311 registration fields to their controls, AI, camera and
training consumers. Wall alignment, sliding and item use, plus ledge catch,
hang, shimmy and climb, connect another 20 registration fields. The unchecked
drawn-idle guard fallback, jump's neutral-clip fallback and ledge controller's
failed-grip request overwrite retain their original behavior. Motion actions remain
distinct from motion IDs, callback phases and inventory kinds. This humanisation
preserves existing matching coverage; the remaining drafts still need exact matches.
Nineteen water actions now connect wading, surfacing, strokes, diving, hiding,
grappling and the breath item to their control, damage, AI, camera and training
consumers. Pickup and body-search actions are named too, completing another 23
motion-registration fields. The original clip headers distinguish the normal
and fast strokes; dive completion can still overwrite the shallow-water fallback.
Eighteen hurt actions now name directional hits, status reactions, water damage
and knockdown/recovery. Body dragging and ordinary, poison and drowning deaths
add five more names, connecting 57 motion-table fields. The original downed-to-death
handoff retains its action while changing the actor state.
Suspicious noticing, quadruped rice pickup, lethal poison-dart reaction and
animal water death now connect another 59 registration fields to their callers
and playback. Rice effects still occur on contact, and animal water-death
playback still skips the ordinary drowning path's shoreline probes.

Twenty-four actor audio cues now have names: four banked voice cues and twenty
shared effects, used by 60 references across movement, combat, water, ledges and
item controls. The routing retains its signed bank test and bitwise OR. Player
footsteps keep their direct fixed-volume call; ready nonplayers use the same cue
through positional playback. Other cue identities remain to be recovered.

Eleven map-action IDs now name traps, breaking/sinking floors, alarms, rolling
objects and fatal falls. Trigger/timer bits and trial switch/emitter tags connect
their setup, contact, terrain and actor-physics consumers. Paired trap IDs retain
ALT labels where their layout distinction remains unresolved. Both four-direction
trial trap-offset tables now have matching C initializers (32 bytes).

Use the user's original disc; no game content is supplied by this repository.
The build uses the pinned Nix toolchain adapted from `tenchu-decomp`.
Source provenance is recorded in [SOURCES.md](../SOURCES.md).

```sh
./dev.sh python3 tools/extract.py '/path/to/Rittai Ninja Katsugeki - Tenchu 2 (Japan).zip'
./dev.sh ./Build check         # GAME.EXE
./dev.sh ./Build check-all     # five executables and eight modules
./dev.sh ./Build test          # parser/tool regression tests and Python lint
```

The importer also accepts a CUE, raw BIN, ISO or extracted disc directory.
Inputs go under ignored `discs/jp/`; output images, ELF files and linker maps
go under ignored `.build/`. Each build verifies the input revision, compiles
declared C units with GCC 2.8.1 and maspsx (GCC 2.7.2 for verified complete PsyQ
objects in `config/compiler_profiles.json`), assembles reviewed
assembly source directly, preserves remaining spans from
the user's image, links them at retail addresses, and checks every output byte.
Source units must occupy their declared spans; unowned data/BSS fails the link.
Units can declare additional `rodata` and `sdata` spans for compiler-generated
data. Their addresses, sizes and bytes are checked independently of text coverage;
data lengths exclude the following original padding.

There are **1,438 matching game C functions across thirteen images**, counting shared
functions separately in each image. Another 36 matching SDK functions are tracked
separately. GAME.EXE has 496 matching game C functions, 18 complete nonmatching
game C drafts and six reviewed handwritten game functions, covering all 520
currently identified game-region boundaries. TRIAL.EXE has 505 matching game
functions, 18 complete nonmatching game drafts and six reviewed handwritten
functions, covering all 529 entries in its bounded game-region census. Twenty-seven
matches are complete original eight-byte stubs: fifteen empty returns and
twelve zero returns. Their original roles and parameters remain unidentified;
matching those bodies does not complete humanisation or the whole-image audit.
Its four null-returning item
creators, fifteen inert dispatch handlers and full 29-entry item table now match.
The census includes shared engine bodies omitted from earlier counts.
Its settings reset, two-byte name trimming/cursor helpers and
font-code lookup match; the complete 328-byte mission-record insertion also
matches, including its backward whole-record copies and time/effort ranking. Text-span,
centered, time/number and full-width renderers also match, together with seven
card-status notices and their activity indicator. Three confirmation wrappers
and the shared yes/no label data match, together with their complete confirmation
controller and its per-layout font-colour restoration. The extended colour/blend
layout renderer and its three page tables match. The complete 1,376-byte card-format
controller now matches too, including both two-line unformatted notices. Mission
filename generation, title preparation, card-title copying and the sampled
checksum also match, with readable file-string data and metadata fields.
Cache removal/publication now matches. The complete name-entry screen
now matches too, with named keyboard categories, cursor state, editing and rendering.
The complete mission-settings page, switch table and objective/map/character
label catalogs also match; its stealth and objective bits are named through
mission, HUD and AI consumers. The file-transfer controller now matches, including its separate refresh and
accept flag writes. The mission save-list remains a complete readable draft;
the dialog catalogs and initial list state match.
The trial AI module now also owns matching C data for 112 actor definitions,
63 model names, 84 previously catalogued motion-registration tables, two
unassigned tables and seventeen empty registrations, plus shared stealth events
and weapon timing. Its 17 callback selectors and six combat dispatch slots also
match, with named thinking codes shared through setup, creation and placement.
Direct pad modes remain separate from the four encoded AI callback fields.
Trial-specific settings and table choices are preserved. The complete 16,840-byte
motion-table region now has matching C ownership; the intended actor assignments
of the two unassigned tables and empty registrations remain unknown.
The complete 1,832-byte trial terrain collision builder now matches, including
its short coordinate arithmetic, ordered surface layers and object-dependent
ground suppression. Its source uses the established terrain class/slope names.
The complete 1,584-byte terrain face shader also matches, together with all six
lighting/corner tables (244 bytes). The bank/kind/corner layout, short metadata,
unmasked first rotation and retained fourth shade on slope triangles are explicit.
The complete 3,872-byte terrain-face preparation now matches too, including its
136-byte frame, neighbor height limits, hidden-face culling and slope-band merging.
The original occupancy stores on three sides and their omission on the east
side are retained.
The complete 712-byte terrain-model shader now also matches, including packed
rotation cuts, material-dependent distance bands and paired shade-byte writes.
The chunk bounds, rotation corners, six visibility-limit rows and ten theme
resource paths now also have matching C definitions, recovering 315 data bytes.
Corpse-investigation AI now matches in GAME and the trial AI module, sharing
named approach/look-around phases while preserving their different alert filters
and idle-callback choices.
The trial map editor now has 38 matching functions / 27,596 text bytes,
including resource initialization/shutdown, its command menu, save-before-exit
prompt, the complete scene renderer, cursor projection, panels, HUD,
placement-model drawing and smaller control helpers. Its resource strings,
panel/HUD initializers, height/slope
tables, placement/preview scales and route-icon offsets also match.
The resident 75-entry actor catalog and Japanese labels, twelve per-map actor
lists, editor direction table, initial state and menu path now have matching
C ownership too. The direction table's last-row overread and the catalog search's
missing kind-255 terminator are documented without changing their instructions.
All 42 functions in the provisional census now have complete source: 38 matches
and four nonmatching drafts. The main loop matches all 1,508 bytes and its
original 56-byte frame, including the shared settings/save reset path.
The actor-editing draft now has the original 1,956-byte length, with 19 instruction
words still differing in its frame and deletion flags.
The actor-choice builder now matches all 580 original bytes,
and the actor palette matches all 684 bytes with signed-short placement indexing.
The 2,108-byte scene renderer now matches its full original body
and 136-byte frame. The terrain palette now also matches all 2,232 bytes and
its original 272-byte frame, including the rotating model strip, height icons
and terrain/object brush preview.
Patrol drawing now matches all 1,968 bytes and its original 120-byte frame,
including movement/action icons, projected lines, clipping and preview progression.
Data ownership, boundary review and matching the remaining drafts are unfinished.
MENU.EXE has 125 matching game
functions, including startup/dispatch, image/fade helpers, parent options and
button prompts, difficulty, sound-mode, volume, control-type, vibration and
save-options screens, the complete card-load dialog, and audio lifecycle/bank
loading and sound-effect playback. Model cleanup and the motion loader/manager
also match; six shared handwritten renderer/spline functions are counted separately.
Its records-number renderer, stage-name loader and screen layout/stage-order
tables also match. MENU and SAVE share all five matching Tenchu heap routines.
The title controller now matches all 1,268 bytes; its two movie loops and menu
activation share the original state local. The separate narrated
prologue now matches all 1,168 bytes, retaining its twenty moving text panels,
byte colour arithmetic, narration wait, input/fades and cleanup. Records remain
a complete nonmatching draft. MENU's startup memory-card controller and both switch tables
also match.
Its bounded game-text census has 139 entries: 125 matching C, six handwritten
functions and eight complete drafts, including shared font selection.
The mission selector has a complete draft; its layout, motion registry, unlock
sequences, resource paths and complete Japanese briefing catalog match. The
catalog has 29 three-line entries: eleven each for Rikimaru/Ayame and seven
for Tatsumaru. Its corrected extent ends where the title layout begins.
Its music/narration catalogs and prologue paths also match. The full save dialog
has a readable draft; its memory-card title and yes/no labels and pointer table match.
SAVE.EXE has 75 matching C functions / 17,548 text bytes. Its startup, executable
handoff, screen clearing, shared image/prompt helpers and audio now match. The
bounded save region has 80 entries: 75 matching C, one handwritten spline,
four complete drafts. The save-screen
controller now has a readable 5,240-byte draft against the original 5,288 bytes.
Its initial state, file/title and choice data match, together with the shared
48-message card catalog in MENU/SAVE. Boot has 50 matching C functions. Boot startup, screen
clearing, movie playback, its logo
controller, audio helpers and frame presentation now match; the shared handwritten
spline evaluator is counted separately. Boot's bounded game-text census has three
remaining shared drafts: file-pack loading, disc lookup and debug menu. Disc
lookup now emits the original 1,380 bytes in all five executables; only its
56-byte versus 64-byte frame remains different. The 36-byte integer clamp now matches in all five executables, preserving its
lower-first signed tests of wrapped 32-bit differences. Further standalone matches
and complete data ownership remain open.
The trial menu-layout module has twenty-three matching functions, including title and
results screens, record-name submission, record-code drawing, preview cleanup,
unlock handlers, results-save dispatch, briefing audio and the save checksum.
Its file-action menu, copy-port selector, delete controller and four copy notices
also match, together with the complete card-transfer controller and progress-save
header helper, complete preview initializer and briefing page. Title, play-list,
edit-list, briefing and results layouts, dialog and copy-port state, motion
registry, unlock sequences, record-code alphabet/buffer and resource paths match.
The record-code encoder, both play/edit lists and the progress-save controller
have complete nonmatching drafts. The encoder now differs at 20 instruction
words, retaining its original 1,264-byte length and 128-byte frame. Progress-save
state and filename/title data also match. All 27 bodies in the provisional census now
have source, with four still needing instruction matching. Saved preset records,
code seeds, availability and editing flags now have verified names and types. All eleven game-side movie functions now match in each of the game, menu
and opening modules. The opening copy retains its larger acquisition/decoder
wait limits. Boundary audits, game data ownership and humanisation remain incomplete; preserved library implementations do not count
as missing game source. MENU, SAVE and TRIAL now share exact readable text drawing,
extended-glyph lookup, bitmap expansion and font-region initialization. Their
432-byte glyph allocator now also matches, and its per-frame cursor is named
in the shared presentation routine. The complete 648-byte glyph renderer now
matches in all three images, including its saved-register allocation.
Their shared font-selection draft also emits the original 268 bytes and exact
palette, with only the unresolved 80-byte stack-frame gap preventing a match.
Card service initialization, shutdown, synchronization, directory enumeration and
save-header construction also match in all three images. The shared polling
controller and 20-byte switch table now match too, preserving the separate
refresh/accept flag writes around the source's request assignment. Trial footprint
neighbor and rectangle tables now match as C data. The footprint-extension
draft now emits the original 1,608 bytes and 80-byte frame, with only nineteen
instruction words differing in A3/T0 allocation. It remains nonmatching.
TRIAL's image archive, image-layout renderer, both sprite slicers, centered fade
and button prompts now match shared menu source. Its archive retains the larger
68-image cache. The button-image paths also match in MENU/SAVE/TRIAL.

Actor control, combat, physics, AI and item code now use named states derived
from T2's main/trial handler tables, plus verified equipment, terrain/contact
and visibility flags, plus suspension, sleeping-bomb status and the state-dependent
alert marker. The byte-sized state field, action-to-state arithmetic,
unchecked dispatch and cached AI flag publication remain unchanged. Weapon
draw/sheath, contact add/remove, trail stopping and conditional
weapon swaps now have shared named modes at their main/trial callers. The swap
flag remains distinct from the draw flag. This readability work adds no matching
coverage. Logical pad actions now connect the
four input presets, AI and actor handlers, including the context-dependent
guard/dodge/carry button; short casts and input history retain their original form. The shared saved-state initializer
now matches all 316 bytes in GAME, TRIAL, MENU and boot, preserving the defaults
and descending clear order across their common state layout. Collision setup
and item/projectile responses also use named body, weapon, object, disabled and
non-solid flags. Non-solid contacts remain available to pickup handling while
physics and projectile impacts skip them.

AI awareness now has named idle, suspicious, combat and search states across
main/trial dispatch, pursuit, placement and combat/item consumers. The AI-enable
flag and callback-slot layout are documented separately from each callback's
internal phase and the actor's animation state. The victory program now matches
in both GAME and the trial AI module, including its 32-byte frame. Its delay,
celebration, weapon-sheathing and finished phases have names; it returns zero
pad input while advancing actor actions. The newly matched victory body adds
two function instances; awareness naming itself adds no matching-function credit.
The chase-input helper also matches both images, including its 48-byte frame and
shared zero-input exit. Movement uses coordinates sampled before choosing a new
chase offset, preserving when that offset first affects steering.
Corpse discovery also matches both images, sharing the observer scan, vertical
limit, terrain ray, alert and timer-reset code while retaining GAME's extra
actor-kind exclusions.
Sight outcomes now distinguish unchanged, unseen, lost, noticed and recognized
results through perception, input dispatch, bait and combat programs. Alert
callers name the half, three-quarter and full duration choices; the shared
600/450/300-tick table now matches in GAME and the trial AI module. Signed timer
narrowing, geometry sampling, cached results and alert overrides remain intact.
AI direction inputs now use the pad-button names throughout steering, patrol
and combat. Packed forced-input words expose their button and countdown halves
while retaining the original timer arithmetic and random transitions.

Item controllers now use named dispatch states across launch, flight, embedding,
pickup, falling and dropped-item paths. The shared GAME/TRIAL handler table,
signed-short field and original next-tick transitions retain their exact bytes.
The 21 campaign inventory identities now also have names through item creation,
AI selection, use, loot, unlock placements and equipment selection. Additional
projectile/model identities remain distinct from dispatch slots. Trial's document
and three scrolls have explicit aliases for reused campaign slots; matching C
tables preserve the different carrier and editor-placement orderings. These
readability changes add no function matches.

Terrain classes, X/Z slopes and the actor's explicit blocker-contact flag now
have shared names. Partial material-bit tests and the original unscaled blocker
Y response remain unchanged. Main-game resource paths now have readable C
ownership for mission, item, actor, map and campaign loading: 89 named strings,
with four terrain paths shared exactly by TRIAL. This adds 2,269 initialized data
bytes without changing matching function counts.

The retained save block now names its shared 16-byte mission statistics and
48-byte campaign exploration bitmap. Direct AI detection writes and the save
checksum refer to those fields; the GAME/TRIAL statistics pointers and campaign
map initial state also have matching source ownership. Campaign objectives and
signed outcomes have names, while trial record suppression remains a separate
byte value. The original objective fallthrough and outcome narrowing are preserved.

Trial's seven objectives now have separate names shared by settings, briefing,
placement selection, AI, HUD and mission completion. The protection mission's
introduction, player approach, facing and destination phases are named, as are
the mission loop's completion/failure/fade phases and editor/menu entry modes.
Its original timer, enemy count, mode, protection phase and character pack
prefixes also have matching C initializers. These readability/data changes add
no matching functions; the mission and editor drafts still need instruction matching.

GAME and TRIAL now share matching source for all 2,788 bytes of camera poses,
mode selectors and stealth origins, plus their smoothing defaults and initialized
camera state. Named camera modes extend through actor/item controls, terrain,
resurrection, training and trial mission scenes. The camera drafts' unresolved
stack/register differences remain outside matching coverage.

The complete 1,720-byte model-fragment initializer now matches in GAME and TRIAL.
Its one-based face thresholds retain the fixed 64-fragment pool, strict division
comparison, original RNG order and repeated writes to the first texture coordinate.

Main-game map-object collision registration now matches all 564 bytes. Its
separate non-solid branches retain the original halfword range test. Within the
currently bounded main game region, the instruction inventory finds no uncovered
bytes or direct-call targets lacking reviewed entries. Fourteen unresolved data
pointer targets belong to the drafted attack controller's switch table; this
does not complete the whole-image code/data audit.

The main world renderer now matches all 1,744 bytes as readable C, including
sky/backdrop drawing, resident cells, object/streaming updates and effect colours.
Its blue effect still tests blue + 32 and keeps unadjusted blue when that sum
is below 247.

The complete 3,972-byte mission-results controller now matches, including
background dimming, scoring, best-record selection, inventory rewards and
character unlocks. Its first input test still consumes an uninitialized full
word; subsequent pad values are signed shorts.

All thirteen images rebuild exactly, including preserved unrecovered spans.
GAME.EXE currently contains **496 matching game C functions** and eighteen
retained SDK functions. Together they account for 300,740 text bytes. It also has
2,430 bytes of C-generated read-only data and 825 bytes of small data, alongside
42,992 initialized data bytes. The effect dispatcher includes 48 reviewed
inline stack-switch instruction bytes within its C unit; the actor frame routine
and terrain probe each include another 24. Map visibility includes 64 reviewed
SDK inline GTE matrix-load
bytes within its C unit; the map-cell screen
predicate contains 144 reviewed inline GTE screen-store bytes. The object screen
predicate contains 68 reviewed SDK inline matrix-load/screen-store bytes.
Six reviewed handwritten functions / 8,164 text-section bytes are tracked separately
(including the face renderer's 56-byte dispatch table). Nineteen reviewed SDK entries
cover rotation, roots, normalization, matrices and stack/transform operations, adding
3,800 bytes and bringing assembly to 11,964 bytes / twenty-two units;
another 18 main-game bodies have complete nonmatching C drafts. All 520 currently
identified game-code boundaries now have reviewed source. This is the game-region
census, not a completed SDK, data, indirect-call or whole-image audit.
The complete `rsin`, `sin_1` and `rcos` bodies and their 1,025-entry quarter-sine
table now match in GAME and TRIAL. Full T1/T2 instruction comparisons establish
the shared routines; the older compiler is selected only for their complete
original text groups. Across both images, 213,060 scalar and 10,080 movement/alias
cases pass with retail, rebuilt and independently linked C. The C lane relocates
the table and rejects reads from its original address. These arithmetic checks
add no ordinary-play evidence or game-function matches.
The complete `ratan2` angle routine now has a separate readable SDK draft in both
images. Its 380-byte output remains nonmatching against the 372-byte original.
The 1,025-entry ratio table matches exactly in both images, including 189 entries
that differ from a naïve rounded arctangent formula. With relocated C code/data,
70,852 angle cases, 2,232 direction cases, 3,072 distance/output-alias cases and
1,211 main patrol cases pass. The two zero/INT_MIN input pairs retain their divide
traps; other full-word wrapping and signed table values remain intact. These are
CPU/source checks, with the existing bounded GTE model and supplied patrol action
changes, not ordinary-play evidence or additional matching functions.
The complete `RotMatrixX` SDK assembly now matches in GAME and TRIAL, with a
separate readable scalar C companion. Its packed 4,096-word sine/cosine table
adds 16,384 exact C data bytes per image, using the verified quarter-wave values.
Another 81,920 rotation and 264 table/output-overlap cases pass all four lanes:
retail, rebuilt, independently linked assembly and scalar C. Fragment callers
also pass 480 drawing cases and 124 carried lifetime ticks, retaining the shared
rotation accumulated between fragments. Camera composition/projection and the
existing bounded GTE model remain explicit fixture boundaries. The scalar body
emits 352 bytes against 408, so it adds no matching C function. Original SDK
object/compiler provenance remains open; reviewed assembly is reported separately
from the six established handwritten game functions and matching C.
The complete `RotMatrixYXZ` and `RotMatrixZYX` constructors also have exact
652-byte SDK assembly bodies and readable scalar C companions in both images.
The complete T1 YXZ body agrees after verified relocations; T2 callers establish
the ZYX convention independently. The scalar companions emit 496 and 484 bytes,
respectively, and remain nonmatching. Another 148,992 constructor and 2,688 overlap
cases check signed angles, wrapped products and live table reads after the first
three output stores. Each image passes 18 coordinate and 16 creation/release cases,
plus 1,024 updates over 256 carried model frames, executing actual allocation,
coordinate initialization, source constructors and cleanup. This adds no
ordinary-play evidence; original SDK compiler classification remains open.
The SDK matrix-publication and coordinate-composition wrappers now match another
172 C bytes per image. A complete coordinate-initializer draft preserves the
32-byte matrix copy, retained fields, zero/WORLD parent sentinels and child link.
It emits 108 bytes against 112 under the normal compiler; its exact older-compiler
probe remains outside matching coverage pending original object attribution.
Each image passes 162 initializer overlap cases, ten matrix publications and
450 compositions, plus the complete model coordinate/creation/lifetime cases.
Source relocates the identity storage and rejects original-address reads. Actual
SDK matrix callees execute with bounded COP2 arithmetic; flags, timing, rendered
output and ordinary play are not established by these checks.
The parent-side matrix composition wrapper adds another 128 matching C bytes per
image. Complete world/screen hierarchy drafts preserve cache stamps, parent walks,
live stack entries and shared-state aliases. Their 656/668-byte output remains
nonmatching against 696/712. The hierarchy checker executes relocated complete
source through 5,040 cache cases, 160 overlap cases and 256 carried model frames
per image, including actual creation, animation updates, world/screen queries
and release. Shared SDK state moves; old-address reads and writes are rejected.
GTE flags, projection, pixels and ordinary play remain outside these checks.
Four camera SDK helpers add 608 matching C bytes and a 140-byte axis switch table
per image. Complete reference-view and coordinate-scaling drafts preserve wrapped
magnitudes, ordered overlapping copies, live view reloads and parent transforms;
they emit 984/236 bytes against 976/236, with one differing jump in the scale helper.
The axis object has a verified complete-object GCC 2.7.2 profile; the other new
source uses the normal compiler. Per image, independently linked source passes
2,217 scale, 1,714 axis, 890 twist and 260 complete view cases, plus 256 carried
camera/model frames. Actual SDK math instructions execute with the existing
bounded COP2 model; ordinary-play evidence remains unchanged.
Projection setup, ordering-table reset/submission and the packet-pointer getter
add 172 exact C bytes per image. The complete 3D initializer and pointer setter
remain drafts. Their new checker relocates SDK state and passes 318 control cases,
392 initialization cases and 128 carried graphics frames per image through actual
game initialization, presentation, table compaction and recovered view source.
Display setup/offset application, GPU calls, VSync, fonts and low-level table fill
remain supplied boundaries; these checks add no ordinary-play evidence.
The complete TIM parser adds another 228 exact C bytes per image, preserving
unchecked block lengths, overlapping descriptors and retained palette fields.
Each image passes 4,760 parser cases (including fourteen partial-publication faults)
and 89 image/sprite/bundle/loading/item consumer cases with independent source.
The trial pause checks also link the recovered parser through 267 scalar/eight
live cases and six complete mission sessions / 920 frames. GPU and acquisition
boundaries remain supplied; no ordinary-play coverage is added.
The complete SDK sprite renderer and ordering-table insertion helper now have
readable shared GAME/TRIAL drafts. They emit 1,284/152 bytes against 1,272/152;
register/scheduling differences remain outside matching coverage. Each image
passes 560 packet-link, 528 sprite, 168 overlapping-buffer and twenty live-mutation
cases, plus forty complete sprite/HUD consumers and 128 carried HUD frames.
SDK state relocates and original reads are rejected. Matrix/projection replies
remain supplied; packets are checked without claiming rendered output or play.
The complete background renderer and its three packet helpers now have readable
C drafts shared by GAME/TRIAL. Their scalar matrix-scaling callee matches all 288
bytes per image. Each image passes 2,064 CPU cases and 144 carried background
frames through actual game creation/drawing/freeing, allocation and recovered
trigonometry. Source SDK state and sine data relocate; original storage reads
are rejected. The checks retain zero-width edge tiles, signed scrolling, UV
clamping/wrapping, packet/input overlap and live field changes. Original matrix
instructions execute with bounded COP2 arithmetic; these are not GPU or
ordinary-play checks. The four drafts remain outside exact C coverage.
Complete display initialization, buffer definition/swapping, clipping, offsets and
clear-packet construction now have shared GAME/TRIAL source. GsInitGraph and
gte_init add 192 exact C bytes per image; eight complete SDK drafts remain
nonmatching. Full T1/GAME/TRIAL bodies agree after verified relocations. The
checker passes 614 standalone cases and 192 carried game presentation frames per
image with SDK state relocated, including 36 zero-width initialization traps and
unchecked neighboring-buffer aliases. Actual geometry-offset/far-color transfers
and ordering insertion execute. GPU publication, geometry hardware initialization,
synchronization and low-level table filling remain supplied; ordinary-play evidence
is unchanged. Main SDK review now covers 60 of 452 provisional entries.
Complete square-root, inverse-root and vector normalization now have 580 exact
reviewed SDK assembly bytes per image, with separately checked scalar companions.
Two 192-entry tables add 768 exact C data bytes per image. Signed neighbor reads,
zero-vector lookup, low-halfword inputs, overlapping outputs and trapping square
sums are retained. Four execution lanes pass 14,014 root/inverse pairs, 3,723
normalizations including 336 traps, 207 overlaps and fifteen live changes per image.
Actual height queries and complete terrain/item/grapple traces pass 1,714 consumer
cases and 96 carried aiming calls. GTE flags/timing and scalar companions' GTE
register side effects remain outside the bounded numerical model; exact assembly
preserves the original instructions. Matching C text and ordinary-play evidence
are unchanged.
Seven complete matrix operations now add 1,140 exact reviewed SDK assembly bytes
per image. Five have independently checked scalar arithmetic companions; the two
hardware publication routines retain their COP2 transfers. Multiplication keeps
saturated coefficients and sign-filled matrix padding; long-vector application
keeps narrowed high parts and word wrapping. Four execution lanes pass 450 products,
13,056 vector applications, 1,560 aliases, 25 live changes, thirty publications,
450 complete coordinate calls and 256 carried vector rotations per image. The
model hierarchy and background suites also execute independently linked matrix
source through their complete game lifetimes. Matching C, data and ordinary-play
coverage are unchanged; GTE flags and timing remain outside the bounded model.
Complete PushMatrix, PopMatrix and RotTrans now add 368 exact reviewed hardware
assembly bytes per image. Their cursor/slots, diagnostic strings and shared return
slot add 738 exact C data bytes. The transpose helper has a complete 68-byte draft
against 64 original bytes, preserving interleaved loads/stores and partial aliases.
Each image passes 208 stack/fault, four live-order, 211 transform/flag and 85
transpose cases, plus 42 nested calls and 35 camera register-bank regressions.
The story camera independently links six SDK bodies through 816 carried steps;
reference-view checks now link transpose and matrix dependencies through 260 view
cases and 256 carried camera/model frames per image. Null flag stores, unchecked
stack offsets, shared diagnostic returns and retained fields remain intact.
Matching C and ordinary-play coverage are unchanged; FLAG computation and hardware
timing remain outside the bounded numerical model.
The results-number renderer now matches all 212 bytes, including live sprite/text
reloads and its empty-string path. The full results-screen draft retains the
uninitialized first-input word and the signed-short narrowing of subsequent
polls. Its 600 saved score/reward cases, 28 complete framebuffer/resource/input
cases and 22 number-rendering cases pass; device calls remain supplied boundaries.
The adjacent movie lengths, rank rewards and chapter-title mappings now have
140 bytes of exact C data. Complete consumers with relocated tables pass 646
preparation regressions/entry records, 777 title selections/live changes,
47 movie cases and 608 complete results calls / 145,920 framebuffer rows.
The last group includes all 600 existing score/reward inputs and eight live
reward-table reorderings. Original table reads are rejected in the source lane;
these checks add source-data evidence without changing the matching draft counts
or ordinary-play coverage.
The main mission's healing and power commands now own another 76 exact C data
bytes. The complete mission and TIM parser execute with relocated command data
through 346 existing lifecycle cases and 171 complete authored sessions / 16,271
frames. These preserve signed input comparisons, uninitialized history, live
table changes, detection-byte wraparound and repeated pauses. Named save flags
now describe character unlock, all-Grand-Master progression, gameplay handoff,
damage display and the power attack's five-health cost / 1,000 damage. No new
matching function or ordinary-play evidence is claimed by this data/naming work.
`game/event.bin` adds **39 matching C functions / 23,956 text bytes** and
200 bytes of C-generated switch tables for story
loading/setup, playback and cleanup, map selection, motion, interpolation, actor
dispatch, camera updates, retained control reset, drawn/skipped presentation,
facial animation, image/palette helpers, actor flames, caption preparation/
glyph conversion, placement and upload, sprite/portrait loading and clothing
texture assignment and nested texture archive upload.
Its playback loop includes 48 reviewed inline scratchpad-stack instruction bytes.
All 39 currently identified event functions now match, including the complete
940-byte character loader. The module data-ownership audit and humanisation
remain open.
The command dispatcher matches all 2,412 text bytes and its 152-byte switch table.
Named expression tags distinguish animation start/stop, flames and unchanged
channels. Effects require an exact frame; expressions can run one frame ahead,
and each channel can independently dispatch flames.
The 664-byte caption renderer matches, including colour/blend packing and the
inclusive right edge. Its per-page counters are named as glyph counts through
packing, placement and presentation. The caption state and both VRAM regions
have matching C initializers, retaining their overlap and the unchecked cursor.
The 760-byte object loader now matches, retaining its read-after-free of a
temporary model instance and slot-dependent palette/UV patching. The 940-byte
character loader remains a complete draft that compiles to 928 bytes.
The 608-byte texture archive uploader matches;
resource checks retain 719 cases and a twelve-call carried sequence with actual
bundle, TIM, model and allocator code. File acquisition and GPU calls are supplied.
Three event data units now own **656 bytes**: six character texture regions with
four adjacent sprite origins, the caption state and regions, and all 142 event/map
pairs in their original order. Clothing slot six deliberately overlaps the sprite
origins. Independently
relocated C data and eleven complete consumers pass the existing resource suite,
1,140 map lookups, 150 retail-layout resource cases and 1,408 face-decoder/alias
cases. Exact table reads/values, guards and returning ABI agree; original table
access is rejected. First-match lookup, unchecked following-row/slot reads and
live table changes remain intact. These checks add no ordinary-play evidence.
The game data module adds **seven matching C functions / 8,968 text bytes** and
92 bytes of C-generated switch tables:
mission attack-table initialization, equipment-description texture generation and
drawing, mission scenario dispatch, periodic arrow attacks and the complete
training controller and equipment selection. All seven provisional function
boundaries now match. The 3,732-byte equipment selector and its 52-byte switch
table retain the original signed-byte highlight tint.
Historical fixtures covered 88 JP equipment traces / 26,100 updates and 53
supplied edge cases. Historical training fixtures covered 886 supplied cases;
runtime checks are no longer part of the work.
Module coverage is **25,516 C data bytes**, from 31 data-only units and the
initializer's attack-table pointer, plus 713 rodata bytes. It owns 130 actor
definitions plus sentinel, 78 model names, 86 selected motion registries and
72 mission/character cast lists, alongside stealth events, weapon timing and loot.
The complete 16,872-byte motion-table region also includes fifteen empty
registrations and two unassigned tables. One unassigned table matches trial's
Kizoku registration, but main kind 6b still selects its original OL table;
the other is a duplicate civilian registration. Their intended main assignments
remain unknown. Shared registrations and mutable clip caches are preserved.

Equipment descriptions, 22 Shift-JIS messages, 19 selection cells, raw pad
command sequences, resource paths, all 27 training lessons and known course/state
data also have matching source. Named training commands retain the signed-short
dispatch and identify the underwater-action exit correctly. Outside the selector
and its table, 31 original bytes remain: fifteen bytes in inter-object gaps and
sixteen bytes of unidentified storage. The selector's single color-load difference remains open.
Historical registry fixtures covered two library bindings,
2,404 selections and 2,560 carried playback frames with original/rebuilt code
and independently relocated C data. Clips are authored fixtures; actual model
assets, matrix publication and ordinary play remain outside these checks.
The 21 stealth sequences retain packed blood directions and named voice/weapon/
motion controls. Twenty-eight character/style and map-twelve executions pass
3,359 carried event frames / 196 cues; 84 additional cases preserve exact-frame
gating and the controller's missing end-marker guard. Weapon timing adds 276
cases across all 22 overrides and the duration/3 fallback. All 47 loot definitions
and six destination slots pass 1,024 actor-kind/RNG cases. Saved JP death,
transition/floor and loot records also retain their 27,600 / 23,000 / 13,000 passes.
The game movie module adds **eleven matching C functions / 1,876 text bytes**
and eight read-only initializer bytes. Every identified game-specific streaming
body is recovered: setup/cleanup, frame acquisition, double buffering, slice
callbacks, timeouts, CD retry and volume control. Its MDEC/VLC library remains
raw coverage. The stream checker passes 536 owned cases, including carried
open/frame/close and twenty-slice sequences, with device operations supplied.
TRIAL.EXE contains **505 matching game C functions**, with eighteen retained SDK
functions tracked separately. Together they account for 244,044 text bytes in
381 units, 4,085 read-only switch/initializer bytes, 29,962 initialized data bytes
and 484 small-data bytes. These cover file/module
loading and polling, packed-file lookup, pointer bundles, controller setup and
decoding, input history/commands, vibration, cleanup registration, motion,
terrain, collision, allocation, model construction/coordinates/draw dispatch,
sprites, graphics setup/presentation, TIM images/bundles, loading screens,
backgrounds, effect allocation/dispatch, resource/template initialization, screen
blends, texture animation/scrolling, point/rectangle particles, weapon trails,
effect transforms, primitive packet writers, sprite motion/dispatch, movement
trails, dust/smoke/flame construction, blood motion/contact/pools, impact particles,
water ripples/spray/splashes, rain/snow/thunder, hit sparks, explosions, line trails,
projected/world geometry, story/screen sprites, quad geometry, fragments,
ambient ripple/impact emitters, inventory/selection, notification/image helpers,
item allocation/held models/motion/drawing, item aiming, blade/grapple launch,
rope/trail drawing, item dispatch/teardown, pickups/carriers, arrows, spear traps,
status clouds, gun projectiles, camera terrain/smoothing/clipping/selection/setup,
sound-bank loading, stereo effects,
reverb/volume and XA playback,
geometry helpers and shared actor lookup, drawing, dispatch, actions, weapons,
recovery, wall/ledge/jump, audio and effect helpers.
Its probe and actor-frame routines each contain 24 reviewed scratchpad-stack
instruction bytes; its effect dispatcher includes another 48. Six reviewed
handwritten functions / 8,164 text-section bytes are exact: ordering-table
compaction, three vertex projectors, face packets and spline evaluation, including
the face renderer's 56-byte dispatch table. Nineteen SDK entries for rotation,
roots, normalization, matrices and stack/transform operations bring reviewed assembly
to 11,964 bytes / twenty-two units, all excluded from
matching C coverage.
The shared main/trial rendering checker passes 792 cases and a depth-overflow trap
per image on retail, rebuilt and independently relocated source. Its 98 carried
projection/face pairs retain actual output buffers, packet cursors and ordering
links in RAM and scratchpad. H/RTPT results and bounded face/spline GTE operations
remain supplied; rendered pixels and ordinary-play coverage are unchanged.
Trial's partial census now has 489 reviewed entries: 402 matching C, 39 complete
game/engine drafts, twenty-three unowned SDK drafts and twenty-five reviewed assembly
entries (six handwritten game bodies, fourteen SDK entries with scalar companions
and five hardware matrix/stack/transform routines).
The 348-byte pause-image renderer now matches. Its 267 scalar and eight live
cases preserve four-bit decoding, transparent zero, signed coordinate wrapping,
zero-width reads, cached pixel/palette pointers and live dimensions/page changes.
Six complete mission sessions execute both pause images across resume, quit and
held reset, carrying 920 presented frames. Actual TIM parsing executes; GPU
upload/sync and other mission boundaries remain supplied.
The complete mission/editor session dispatcher, eight resource helpers and two
font helpers now match another 1,188 text bytes and a 16-byte initializer. Tests
cover 164 complete scenarios, seven live handoffs, 25 font/alias/copy cases and
20 cache lifetimes. Six additional sessions execute the actual mission loop
through 1,962 presentation calls. Menu/editor replies, resource acquisition and
preview/image construction remain supplied; ordinary-play evidence is unchanged.
The 164-byte new-mission reset matches, including its full 8 KiB clear, three
record sentinels and 1,024 empty map objects. The adjacent objective-placement
initializer has a complete 992-byte C draft against 1,052 retail bytes; its
152-byte frame remains unexplained. Another 584 scalar, alias and clearing-order
cases preserve all seven objective selections and the objective-2 kind-refresh
exception. Forty-two retained sequences execute reset, objective selection,
actual map decoding and actor setup with real AI assignment. Model construction,
motion/equipment, pickups and pad replies remain supplied; no ordinary-play
coverage is added.
Five trial menu helpers now match 352 text bytes and a 28-byte page table:
whole-character space filling, sprite/background caches, page initialization and
the deliberately empty entry hook. The complete menu dispatcher now matches all
2,204 text bytes, its 40-byte switch table and the 120-byte frame. Direct cancel/launch exits, signed input
comparison and the complete mission owner recover the original code.
Its historical 462 complete CPU sessions executed 29,556 supplied page calls and
30,306 supplied presentations, including settings commit/rollback, mission launch, retained pages,
signed input counters, overlapping settings and 21 actual placement resets.
Another 53 helper cases check odd-length writes, unchecked indices and cache/flag
retention. Independent C relocates all three switch tables and rejects original
table reads; string operations and the selected placement resets execute.
Page bodies, file acquisition, allocation, drawing and device operations remain
supplied in that historical evidence. The matching increment uses static byte
comparisons only; no game runtime checks were added or run.
Executable handoff and fatal-error handling now share exact GAME C. The adjacent
save initializer and diagnostic menu reuse complete nonmatching drafts. Both
images pass ten launch cases, three retained cleanup registrations through two
launches/six callbacks, four complete save resets and six fatal paths through the
actual menu. Another 278 menu cases and twenty retained menu sessions pass per
image, including title-cache aliases and live mutations. Independent C, guarded
state and returning ABI are checked; fatal paths stop at exit with its original
frame intact. Loading, arbitrary callbacks, CD/Exec, font, pad, presentation and
exit are supplied; actual executable transfer and ordinary play remain unverified.
All ten HUD bodies now match: initialization, health/awareness drawing, numeric
glyphs, health-slot registration, the clock, mission timers, notices and failure
prompts. The initializer matches all 956 bytes, retaining the 16-bit sprite-height
conversion before calculating each atlas sprite's vertical centre. The clock now
matches all 496 bytes with an explicit leading-zero branch. Named time-notice
events and 30-Hz units clarify the mission bonuses/penalties without changing
the mission draft's compiled instructions, table or relocations.
Another 947 owned cases and two division traps pass retail/rebuilt/independent C;
493 carried calls span 484 HUD/failure frames through notice, health-bar and fade
expiry. Actual pointer relocation, sprite-template arithmetic and all ten HUD
bodies execute. File/TIM replies, item-strip drawing, final sprite/quad submission
and sound remain supplied. Shared numeric source also retains all 4,260 saved
main-image HUD updates. The full 724-byte trial item strip now also matches,
sharing campaign traversal and adding four live carrier slots. Another 431 scalar
cases preserve the first carrier's overlapping X position, signed icon indices,
callback reloads and disabled-selection gating. Another 391 carried calls across
320 full-HUD frames execute actual item search/selection, notifications and
2,155 numeric calls, with 15,192 final sprite submissions supplied. File/TIM
replies, final submission and sound remain supplied; the older isolated HUD
fixture retains its bounded item strip. These checks add no ordinary-play or
rendered-pixel evidence.
The trial checkers pass 1,905 engine cases
and 892 actor transition/contact cases, including independently relocated C and
switch tables.
Another 1,310 I/O cases check pad lifecycle/decoding, filename hashing, pack
lookup, read retries/completion, pointer bundles and cleanup/RNG behavior,
including independently linked C and the pad dispatch table. Device transport,
directory lookup and allocation remain supplied boundaries.
The separate model checker passes 357 allocation, coordinate, color, sprite,
projection, draw-dispatch and carried creation/drawing/release cases. It executes
the actual allocator and SDK coordinate/rotation routines, with matrix/projection
and polygon submission supplied. The trial color effect now matches all 264 bytes;
it wraps blue and replaces zero with 255, while the shared main variant clamps
at 247. Each image passes 24 carried mode changes over all 256 blue values, with
independent C, full table/backup guards and retained current-bank selection. The
shared color-table initializer remains a 292-byte draft against 308 retail bytes.
The audio checker passes 2,416 owned cases, including sound cooldown/panning,
bank ownership and carried XA seek/error/retry/playback transitions. Trial banks
load from the trial directory and omit campaign map-specific reverb selection.
Allocation, formatting, sine and CD-position arithmetic execute; file contents,
SPU/CD operations and callback registration remain supplied boundaries.
Another 1,631 graphics cases cover TIM palettes/bundles, sprite/loading/background
lifetimes, initialization, overflow, frame timing and DMA chains. Actual allocator,
TIM/texture-page helpers, work pointers, table descriptors and independently
relocated compaction execute. GPU submission, table fill, VSync, fonts and file
contents remain supplied; these checks do not establish rendered pixels or play.
Another 2,786 effect cases check pool ownership/exhaustion, mutable-list/weather
dispatch, texture packets and 810 carried ticks through the retail handler table.
Real pool, dispatch, texture and SDK packet routines execute; callback-mutation
cases supply effect/weather handlers. The trial dispatcher omits campaign map
effects. These checks preserve exhaustion, duplicate/adjacent-removal quirks and
arithmetic traps without establishing GPU output or ordinary play.
Another 1,585 screen/resource cases cover pattern geometry, mask/framebuffer
packets, texture templates, eighteen repeated resource-load sequences and 144
draws using the retained templates. The real allocator, bundle/TIM code, template
builders, pool reset and SDK packet helpers execute; file acquisition and GPU
upload/synchronization are supplied. The trial retains the main game effect archive.
Another 2,725 particle/trail/packet cases cover burst arithmetic, integration,
lifetime, transforms, ring buffers, packet overlap and DMA links. Two carried
trails execute actual allocation, scratchpad dispatch, packet writing and removal
over 112 ticks with 462 submissions. Particle projection/matrix composition is
supplied; these checks do not establish pixels or ordinary play.
Another 3,005 sprite cases check construction, RNG order, pool exhaustion,
aliasing, motion, lifetime and division traps. Fourteen construction calls feed
112 actual dispatcher ticks, checking 2,021 sprite submissions. Trial's smoke
motion callback is empty; its constructed particles retain their ages, while
dispatcher expiry and pool eviction remain available. Projection and final
sprite submission remain supplied boundaries.
Another 12,628 weather cases cover allocation, density/timer traps, RNG, block
resets and complete rain/snow drawing. Six carried sequences execute 960 real
dispatcher ticks and check 42,554 line/sprite submissions, including disable/enable
and clear transitions. Trial rain always clears the thunder callback; snow retains
an existing callback. Terrain, matrix/projection, final drawing and thunder
flash/audio remain supplied boundaries.
Another 6,798 blood/water cases check construction, contact, lifetime, geometry,
RNG, aliasing, eviction and explicit traps. Four carried sequences execute 28
spawns and 1,320 real dispatcher ticks, checking 20,573 submissions and natural
removal through wall/ground/water/submerged transitions. The corpse-pool wrapper
passes 180 cases. Terrain, projection/composition, final drawing and sound remain
supplied; the wrapper cases also supply the posed model point.
Another 1,435 scene-effect cases cover quads, fragment construction/drawing,
ambient ripple/impact emitters and hit sparks, including aliasing and exhaustion.
Carried fragment/quad sequences execute 90 dispatcher ticks, checking 2,647
fragment packets and 48 supplied quad submissions through natural cleanup.
Real pool/heap, RNG, matrix stack, normalization, cross products, rotation,
multiplication and packet routines execute. Terrain replies, camera composition,
projection and final quad/sprite submissions remain supplied. The shared
fragment initializer subsequently reached an exact 1,720-byte C match in GAME
and TRIAL through static instruction comparison on 2026-11-27.
Trial's reviewed entries remain a partial census. These checks do not establish
trial captures or ordinary play.
Normal, ready and crouching controllers, status, stealth eligibility and item
initiation now share exact source with the main image. Trial retains its own
item/stealth rules and omits campaign secrets, corpse looting and the steep-slope
crouch stop. Another 7,793 cases and 195 carried state-dispatch ticks pass retail,
rebuilt and independently linked C with full owned buffers, guards and returning
ABI checked. Actual command recognition, RNG, velocity, recovery, consumption
and action wrappers execute. Terrain/ledge replies, motion selection/timing,
posed roots, attack/jump/carry requests and presentation remain supplied.
Swimming, transitions, item actions and death also share exact main/trial source.
Trial retains its rear-bank swim check, old escape vector after later probes,
kind 0x11 falling damage and item drops at death completion. Floor alignment,
medicine and mine placement are verified empty/zero-return trial entries.
Another 3,107 cases and 320 carried actor-dispatch ticks pass retail/rebuilt/
independent C. Two death sequences also run 128 actual item-dispatch ticks,
creating eight pickups through the real pool and carrying them through landing,
with 472 supplied draws. Terrain, poses, motion selection/timing, equipment and
presentation remain supplied boundaries; ordinary-play coverage is unchanged.
The complete 1,204-byte trial water-transition controller and empty eight-byte
healing-effect entry now match. Trial forces kinds 0x10..0x1f with nonzero health
into drowning after depth handling, then can dispatch death in the same frame.
Another 883 scalar/callback/disabled-entry cases and 256 carried actor ticks
verify this handoff, actual swimming/recovery and the disabled breath-item effect.
Four death sequences execute 192 item ticks, sixteen real drops through landing
and 620 supplied draws. Terrain, poses, animation selection/timing, equipment and
presentation remain supplied; these are CPU/source checks, not ordinary play.
All twelve trial actor-state handlers now have readable source. Attack playback
now matches all 5,412 trial bytes and its 92-byte switch table, together with
main's 5,592-byte body and table. The shared source retains trial's ordinary
arrows on every map and the original collision retry, recoil and trail behavior.
Attack entry remains a complete 1,476-byte nonmatching trial draft with eight
register differences, preserving its E0/F0 restriction and unchanged kind-two
stealth styles. Hurt retains knockback item drops, airborne blood on map twelve
and its original recoil and signed delay behavior. The historical combat checks
below predate the matching-only scope; no runtime checks accompany this increment.
Another 5,308 combat cases pass
retail/rebuilt/independent C through full returns.
A 64-tick hurt/death sequence also runs 64 actual item ticks, four real drops
through landing and 256 supplied draws. Motion selection, posed roots, equipment,
projectile/effect creation and presentation remain supplied boundaries.
Hurt playback now matches both images: 2,412 main bytes and 2,408 trial bytes,
each with its 152-byte table. A conditional downed-delay expression and signed
loop comparison reproduce the original shift order without compiler scaffolding.
The main checker compares retail, rebuilt and independently linked source;
trial combat, damage and physics sequences use the normal matching unit.
Trial damage resolution and ledge entry now match another 8,144 text bytes,
plus the original eight-byte zero-return resurrection entry and 120-byte hit table.
Damage shares the exact main implementation with explicit trial differences:
kind 0x11 ignores player melee and receives triple other melee damage; terrain-ray
obstruction and campaign secrets/map exceptions are absent. Ledge entry uses
cardinal probes, accepts hazard surfaces and checks a farther sample. Existing
hangs activate terrain effects before eligibility, retaining traps triggered by
failed checks. Another 5,348 cases pass retail/rebuilt/independent C, plus a lethal
hit carried through 64 actor and 64 item ticks, four real drops and 256 supplied
draws. Revival items are consumed despite the disabled dry-land resurrection.
Terrain samples, poses, motion selection/timing and presentation remain supplied;
these are CPU integration checks, not ordinary-play evidence.
Trial actor activation now matches all 2,340 bytes, sharing main's exact source
with trial corpse-priority quotas, kind-0x10 exemptions, 6,000-unit retirement and
small-population resume rules. Another 1,512 cases pass retail/rebuilt/independent
C, including nine actual body-collision allocation/retirement/reactivation steps.
The complete trial physics draft covers 4,504 retail bytes. Historical fixtures
passed 1,161 cases for terrain recovery, water, hazards, low player probes and
ordered contacts.
Its current static comparison retains 32 stack/frame differences; all non-stack
instructions match, as in the main draft. Historical carried sequences executed
161 physics calls with real terrain queries, including lethal damage through
64 actor and 64 item ticks, four real
drops and 256 supplied draws. Contact generation, poses, motion selection/timing,
equipment and presentation remain supplied; ordinary-play coverage is unchanged.
Another 1,397 geometry cases check line history/color clamping, projected quads,
shadows, world-line narrowing/culling and story/screen sprite projection, scaling
and restoration. A carried line trail and projected quad execute 66 dispatcher
ticks, checking 1,725 lines and 65 quads. The completed trail retires after its
final draw; the persistent projected quad requires explicit release. Real pool,
transforms, SDK normalization and sprite wrappers execute. Matrix composition,
projection and final submissions remain supplied. Explosion construction adds
348 cases to the sprite suite, including 96/30-call RNG paths, exhaustion, input
aliases and sound suppression; sound playback is a supplied boundary.
Another 8,882 item cases/operations cover inventory counting/search/selection,
consume/refund wrapping, notification overflow/blinking/expiry, TIM palettes,
held models, pool exhaustion/recycling, motion/water arithmetic and both model
rotation orders. A carried 80-step sequence executes 504 operations and checks
136 sprite submissions through natural notification expiry. Actual item/pool,
TIM and SDK rotation code executes; terrain/ray replies, water effects, sound
and final model/sprite submissions remain supplied. Other trial projectile/
control bodies and the full item/mission integration remain open.
Another 1,302 projectile/grapple cases and carried steps check item aiming,
shuriken/kunai construction, grapple launch/state helpers, rope/trail drawing and
the complete exact grapple controller. They include 120 real-terrain-cell traces,
33 consecutive blade launches and 215 grapple lifetime steps. Actual item/effect
pools, collision ownership, terrain queries and SDK normalization/trigonometry/
square-root/clamp code execute. World attachments, projection, final drawing,
impact effects and sound remain supplied. The 1,284-byte grapple controller
now shares exact C between main and trial, retaining the cached flight blend
count and the anchored smoothing loop. The retail bodies differ only in relocated
calls/globals. Both complete 1,284-byte bodies match the unchanged compiler profile.
Another 2,077 grapple-targeting cases/operations cover 477 supplied-height cases,
640 real-terrain-cell cases and 960 carried dispatcher ticks. Both targeting
routines and the height query execute; complete guarded state, query order,
normalization traps, aiming transitions, target position and reticle feedback are
checked. The trial final material gate uses 0x300; the main uses 0xf00. Both keep
0xf00 for the missing-height retry. The 940-byte main targeting draft now matches,
and the trial body reuses the same exact shared source with its own mask. Posed
attachment points and final sprite submissions remain supplied. The trial
projectile suite totals 3,379 cases/operations with all 184 independent source units.
Another 456 item resource/dispatch cases and carried operations check eighteen
TIM palettes, twelve full resource lifetimes, 181 dispatcher/aiming cases,
eighteen held-model lifetimes and 227 actual-dispatch grapple steps. Real archive
relocation/upload preparation, heap/model construction, pool reset, SDK rotations,
normalization/squaring and overlay setup execute. The loader replaces four trial
icons, loads sixteen models and clears the four special-item carrier pointers.
It retains reads from the freed texture bundle and the second free; teardown
resets links/handlers without releasing allocations. The complete 1,128-byte
initializer now matches through shared campaign/trial source. Its campaign
pathname buffer remains declared in both builds, reproducing trial's original
296-byte frame; only the campaign build uses it to load the mission map image.
The exact dispatcher omits campaign unlock placement and map exploration while
retaining live list/callback mutations and aiming arithmetic. Six carried grapple
sequences use the real handler table through removal and twelve empty ticks.
Files, GPU uploads/sync, world points, aim replies and final drawing are supplied
boundaries; these are instruction/state checks, not ordinary-play evidence.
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
184-unit executable set and 38-unit AI module execute independently together.
Actual pool, collision iteration, RNG, movement helpers, refresh/notifications and
module alert publication run. Terrain, posed world points, flight-motion results,
drawing, actor action/selection, sound and explosions remain supplied boundaries.
These are owned instruction/state fixtures, not ordinary-play evidence.

Trial shuriken/kunai controllers reuse the complete main drafts and add 488 owned
cases/operations: 462 cases, twelve carried steps and fourteen actual dispatcher
ticks. Collision iteration, trail rings, pool removal and AI-module alert publication
execute with all 222 exact executable/module units independently linked. Shuriken
landing hands ownership to pickup handler 24; kunai landing removes the item and
two subsequent dispatcher ticks remain empty. The existing 1,600 main-game JP CPU
records also pass through trial with actual scaled motion and terrain resources.
Projection, final drawing, impact and sound remain supplied. These are reused
instruction records, not trial play captures. Both drafts compile to the original
text lengths but retain an unresolved eight-byte stack interval, so they add no
exact C coverage.

The trial caltrop controller shares exact main C; scattering reuses the complete
main draft, still 836 bytes versus 844 retail because of speed-store forwarding.
Another 230 cases/operations check scattering, settling, contacts and recycling,
including two SDK traps and six carried sequences with twelve four-item scatters
and 51 actual dispatcher ticks. Settled items skip motion, clear their actor
owners and remain drawable until contact removes them; all four returned slots
are reused. Real pool/collision ownership, RNG and SDK math execute with the full
222-unit executable/module source pack. Another 1,000 existing JP instruction
records pass four-item construction, RNG and control replay with actual terrain
and movement. Posed attachments, final drawing/effects and audio remain supplied.
These checks do not establish ordinary play.

Trial colored-rice placement/control share both complete exact main C bodies.
Another 878 cases/operations cover reservation scans, terrain refunds, color-model
selection and owner collection. A carried sequence includes ten placement attempts,
eight actual dispatcher ticks and two resets. It preserves color release without
collection under status effects, replacement reservation loss when the older item
is collected, and water removal that keeps drawing and leaves stale reservations.
All 222 executable/module units link independently; real ownership, collision
iteration, notification/refresh and SDK math execute. Another 1,200 existing JP
instruction records pass placement and valid-marker updates with actual terrain.
Posed attachments, final drawing, actor action/selection and sound are supplied.
These checks do not establish ordinary play or rendered markers.

Trial arrow construction, poison/nonweapon variants, flight and embedding add
five exact C bodies. The shared constructor preserves the trial's omission of
both main-game fire-arrow sentinel tests. Another 1,259 cases/operations check
launches, mutable distance/RNG, contact ordering, cached-bone attachment, clamp
overflow, expiry and recycling, including eight SDK traps. Three carried arrows
run through 502 actual dispatcher ticks, retaining drawing after final removal.
All 231 exact executable/module units link independently. Actual pool/collision
ownership, iteration, SDK transpose/composition and bounded GTE math execute;
owned motion results, final drawing/impact/audio remain supplied. Another 1,013
existing JP instruction records pass with real terrain and movement, checking
the recorded collision-disable boundary separately from the actual helper.
These are reused main-game records, not trial play captures.

Trial spear traps, smoke/poison/spit clouds and gun projectiles add nine exact
shared C bodies. Another 2,019 cases/operations include eighteen SDK traps and
34 carried launches over 750 real item-dispatcher ticks. Spears preserve ignored
motion results, reversal, expiry and collision work after removal/drawing; clouds
preserve variant emission, delayed collider growth, simultaneous expiry and
recycling; gun shots preserve the two-update delay and trial AI-module alerts.
All 231 executable/module source units link independently. Actual item/collision
ownership, iteration, SDK math and alerts execute. Owned motion/traces, posed
attachments and final effects/drawing/audio remain supplied. Existing JP records
pass 300 spear cases plus 120 terrain lifetime steps, 24 cloud lifetimes / 1,944
updates, and 544 gun shots with actual terrain queries/traversal. The nine known
spear recorder/actual-disable cue differences remain explicitly checked.
These are instruction/state checks, not ordinary-play evidence.

Seven shared trial camera helpers now add 4,636 exact text bytes and a 64-byte
wall-push initializer. Another 3,151 owned cases/operations cover terrain pitch,
wall avoidance, vector/mode smoothing, ceiling/ray clipping, stealth search and
initialization, including three division traps and 144 carried smoothing ticks.
All 198 executable units link independently; real geometry/SDK math, RNG and
color restoration execute. Terrain/placement replies and initialization's update
callback are supplied in owned cases. All 5,520 existing main-game JP camera
records pass with the shared helpers linked together, actual terrain and SDK math;
all 2,000 SDK view-matrix records also pass. These are main regression records,
not trial captures or ordinary-play proof. The other four trial camera
bodies remain outside these seven exact helpers.

All fifteen entries in the 12,464-byte trial camera/math block now have reviewed
source: eleven exact C bodies and four complete nonmatching drafts.
The remaining trial camera bodies now have complete reviewed C drafts: endpoint
construction, placement, first-person view and the 3,460-byte dispatcher variant.
The trial dispatcher omits the campaign death zoom/orbit, chooses death poses by
actor kind, and selects a fixed stealth view on entering freeze mode. Reverse
mode retains unwritten local difference words. Another 368 owned cases cover
those three variants; the draft passes the 360 initialized death/freeze cases.
All 5,520 reused main-camera inputs pass original/rebuilt/independent trial
execution with actual terrain and all 198 exact executable units. Endpoint and
first-person drafts also pass together. Their 33/71 stack-offset differences,
placement's eight frame/save differences, and the dispatcher's fourteen frame/
save plus seven reflection-register differences remain outside exact coverage.
These input replays compare trial builds with each other, not with main-game
expected outputs; no new trial capture or ordinary-play evidence is claimed.
Separate strict replay diagnostics fail for placement in 2,205 records and the
dispatcher in 148. Every corpus difference is the fourth terrain-ray VECTOR word
at 800b878c and its callback payload; camera state and entry/callback counts agree.
The seeded reverse diagnostic additionally exposes coordinate differences from
the shorter dispatcher frame. No comparison is suppressed or counted as a pass.

Five more shared trial engine functions match: map-object action lookup, collision
removal, screen culling, the separate map-vector length copy and mission-loading
graphics. They add 1,728 text bytes using unchanged main implementations and
verified trial calls/globals. The target-aware owned checks pass 225 lookups,
57 screen cases, 386 removal cases, 345 vectors at both length entries, and 732
loading-image cases including two lifecycles with the user's disc asset. All 203
executable units are linked independently. Collision removal, SDK square root,
TIM parsing and allocator free execute; RTPS output, file acquisition and GPU
upload/synchronization remain supplied. Negative counts/indices, repeated removal,
full-width arithmetic, live local/global reads and unwritten odd-row padding stay
visible. Trial's menu overlay also calls the loading helper for steps seven/eight;
its remaining implementation is still open. These checks do not establish pixels
or ordinary play.

Trial object contacts, frame dispatch and array cleanup add three exact functions /
1,928 text bytes and a 48-byte switch table. The contact handler keeps eight object
kinds, fixed fragment cubes and the original object-index explosion exclusion;
trial omits the campaign cell gate, several handlers and item-drop RNG. Its frame
routine burns every body contact, draws static/dynamic objects, then updates
contacts and actions. Cleanup preserves the three stored array pointers and leaves
model ownership separate. Another 599 contact / 129 dispatcher cases, 96 carried
frames and ten repeated-cleanup cases pass with all 248 executable/AI-module
source units linked independently. Actual collision iteration/removal, lookup,
action updates, alerts and frees execute; drawing, terrain replies, effect
construction, rumble and sound remain supplied. This does not establish complete
object animation or play.

Trial object actions add another exact 1,344-byte body and 64-byte switch table.
The retained timers and two terrain-collapse paths preserve active-bit clearing,
callback order, signed wrapping, static model lookup and full VECTOR padding.
Campaign moving/paired-door and rolling actions are absent. Another 428 owned
cases and 1,442 carried action/frame steps pass original/rebuilt/independent C,
including 130 actual contact-to-action frames: a persistent kind-5 body contact
retriggers at frames 0, 61 and 122. The two collapse sequences explicitly rearm
the cleared active bit as an owned input; they do not establish natural animation.
The prior 96 contact frames now execute actual action updates too. No new trial
capture or ordinary-play evidence is claimed.

Trial flame drawing and broken-object creation/free/animation add four exact C
functions / 2,952 text bytes. Static and dynamic object drawing now both match:
1,032 and 1,420 bytes respectively. Dynamic drawing's separate exclusion paths
restore the original index/table registers and 64-byte frame. Trial skips static effect
records, gives tall models a separate distance rule, preserves static X rotation,
and omits campaign cell/near-pitch gates and the breakage sound at state 30.
Placed flames retain trial offsets, scale overrides and invisible-phase reset.

Another 1,501 owned cases and 960 carried ticks pass, including 84 division traps,
five complete breaking lifetimes and three 180-frame flame sequences. The latter
execute actual object-frame drawing, flame collision removal/allocation, contacts
and empty action updates. Both drawing drafts and the registration draft run
alongside all 210 exact executable units. Actual allocation/free, copying, SDK
YXZ rotation and collision registration/removal execute; screen/projection replies
and final submissions remain supplied. Full guarded state, stack vectors,
ordered payloads and ABI agree. These checks do not establish ordinary play or
visible output; loading and the remaining matching differences stay open.

The complete 600-byte trial collision-registration draft retains six address-setup
instruction differences. Fixed kind-specific sizes replace campaign model bounds;
kind 18 skips registration. Unhandled kinds preserve incoming register dimensions,
verified with three register patterns and actual drawing callers. Another 875
cases, 98 carried register/remove steps and 990 full object frames pass all three
builds. The frames allocate/remove 91 contacts across repeated visibility changes;
contact/action stages execute with empty contact inputs. Actual SDK trigonometry,
slot allocation and deferred removal execute. Three overflow diagnostic calls are
supplied and checked. This adds reviewed source and integration evidence without
increasing exact C coverage.

Trial map loading now has matching source for the complete 3,820-byte object
initializer, trap-target selection, the 324-byte trap-coverage query and the
236-byte terrain-action tagging helper. The coverage query preserves row/column
addressing, grouped probe coordinates and strict boundary tests. Separate object
cases, indexed records and coordinate operation order recover the initializer's original
112-byte frame and every instruction. The 32-by-32 grid uses 12-byte working cells, distinct from the campaign layout. Trial's packed cells are two
bytes; the working cells hold additional decoded state. Placement retains
allocation order, trap reuse and tie rules, narrowed trap heights and the original
disagreement between counting and filling object actions at the 125-entry cap.
Tests preserve the resulting writes beyond the counted dynamic allocation.
The checker passes 3,208 helper cases and 302 load/free lifetimes across 288 owned
layouts, with 216 independently linked units. Actual allocation, clearing, trap
helpers, tagging and cleanup execute; footprint adjustment, shading and surface
finalization remain supplied. These are CPU checks, not ordinary-play evidence.

The terrain companion checker executes those three boundaries and their callees.
Footprint placement, surface finalization and four-chunk shading dispatch match
another 1,600 bytes; the footprint query, adjacency adjustment and vertex shading
have complete nonmatching drafts. These preserve 4-by-4 collision masks, edge
extension, rectangle trimming, height rules, skipped surface pairs, signed vertex
offsets and distance-based model shade bytes. Another 3,313 helper cases and 36
carried load/free lifetimes pass with 223 independently linked units, including
inherited register values, aliasing, arithmetic wrap and live metadata changes.
All six terrain helpers execute in the integrated layouts. Complete resource-to-
surface construction, rendered output, ordinary play and the three matching gaps
remain open.

Trial theme resource recovery now includes six exact functions / 2,684 bytes:
theme loading, packed-map decoding, both cleanup paths, terrain-variant lookup
and generated-chunk release. The 1,396-byte theme loader retains its three
metadata-copy loops, texture/model archive handling, conditional template/layout
reset and 1,024 ordered lighting requests. The decoder matches all 612 bytes
and its 48-byte frame; mission-record placement accesses and the signed
object-height comparison preserve duplicate placement counts/tags and terrain
replacement. The shared pack loader remains a complete nonmatching draft.
The resource checker passes 110 lookup cases, nineteen complete map decodes,
28 loads, 44 cleanups and seventeen chunk-release cases with 223 independently
linked units. It carries repeated loads through actual pack lookup, texture
parsing, model creation and release. Signed counts, metadata alignment, input
aliases, duplicate placements, live callback changes and retained archive pointers
are preserved. File acquisition, GPU transport and terrain lighting remain
supplied; the new functions have scalar oracles using the existing verified heap,
model and TIM components. These are CPU checks, not ordinary-play evidence.

The lighting companion now executes that supplied boundary. The 48-byte height
helper matches exactly; the 2,236-byte corner-lighting routine and 1,584-byte face
shader have complete C drafts. Eleven samples at each vertex of a 33-by-33 cache
preserve slope/rotation masks, directional bias, RNG variation and clamping. Face
shading selects samples using packed page metadata, retaining triangle fourth
shades and sequential aliased reads. Edge cases preserve retail reads through
null neighbors into owned low RAM. Another 2,220 helper cases pass, including a
division trap with a deliberately malformed brightness table. Four carried theme
load/free lifetimes execute actual cache lighting and 32 face-shading calls, using
223 independent units. Chunk construction is checked below; GPU output and
ordinary play remain open.

The terrain build coordinator and draw wrapper add two exact functions / 700 bytes.
Face preparation has a complete 3,696-byte C draft for the 3,872-byte original:
neighbor-height culling, slope-band merging, mode-dependent removal and animated
UV edits retain the original neighboring-face writes. Another 687 owned helper
cases pass. Four carried theme/build/draw/free lifetimes execute real resource
loading, both lighting passes, transforms, RNG, face preparation and cleanup in
226 independent units. Eight integrated batches consume the live cache in 1,024
face-shader calls. Chunk geometry, visibility, file/GPU transport and final
object/model drawing remain supplied boundaries. These checks do not establish
generated meshes, rendered output or ordinary play.

The mesh companion now executes the actual chunk builder. Its complete C draft
emits 4,524 bytes for the 4,536-byte original, preserving per-cell allocations,
left/above vertex sharing, slope/boundary retention, face preparation and index
remapping, resizing, compaction and model construction. Twelve owned chunk cases
and four full theme/build/draw/free lifetimes pass with 227 independently linked
units: 76 actual chunks and 9,600 face-shader calls. Checks compare the complete
heap, scratchpad, generated models, call order and ABI. The former TrialMapSettings
field is now correctly typed as TrialTerrainHeaderTemplate. Exact C coverage is
unchanged; file/GPU transport, visibility and final submission remain supplied,
and these synthetic meshes do not establish rendered output or ordinary play.

Terrain visibility and screen sampling add two exact C functions / 4,292 bytes.
The visibility companion passes 124 screen cases, 150 culling cases and four
complete generated-map lifetimes with 229 independently linked units. It executes
actual visibility and all 36-point screen samples, including GTE matrix writes
and COP2 input/output transport. Its full run checks 64 generated chunks, 1,837
screen entries and 12,504 projection triples. RTPT results, file/GPU transport and
final object/model submissions remain supplied; rendered output and ordinary play
remain open.

Collision construction has four exact C functions / 1,964 bytes: capacity
counting, cell ordering, build coordination and map publication. The complete
node emitter remains a behavior-checked draft. The checker passes 128 layout/emission
cases, 72 cell cases, eight publication cases and six actual build/free lifetimes,
including 384 height queries against the generated maps. It runs actual object
placement, footprints, terrain-model shading and publication with 234 independent
units. Capacity remains distinct from emitted count, and the original fifty-unit
height grouping is preserved. These checks do not establish ordinary play or
all malformed-input behavior.

The trial terrain trigger adds 1,284 exact text bytes and a 64-byte dispatch
table. It preserves the actor-kind death-camera gate, fixed-orientation arrows,
spear/smoke directions, live action-array reloads and original stack-word use.
Checks pass 868 boundary cases and 24 trap lifetimes with 48 real launches,
4,824 cooldown ticks and 48 collision/item releases. Another 72 cases carry
published maps through 360 actual height queries, probes, trigger activation,
trap construction and cleanup. The checker links 227 independent executable
units; sound is supplied. These owned CPU fixtures do not establish ordinary play.

The complete trial mission loop now matches all 7,720 text bytes and its 28-byte
objective table, including resource setup, all seven objectives, escort stages,
pause/reset, time bonuses and penalties, failure/retry, fades and cleanup.
Signed-short phase/dying state, staged local initialization, full save-owner
access and explicit timeout/objective branches retain the original 136-byte frame.
The matching increment uses static comparisons only; no game runtime checks run.
Three actor-lifecycle helpers add 480 exact text bytes: patrol cleanup, remaining
enemy counting and thinking suspension. Enemy counting retains the original
divisible-by-ten skip, and the mission consumes only one changed event counter
per frame. Historical checks ran the complete loop from entry and executed those
helpers plus SDK formatting, clearing, direction arithmetic and RNG. Resource,
simulation, HUD, presentation and device calls remain supplied boundaries;
this does not establish resource ownership through the loop or ordinary play.
It passes 330 actor-helper cases, 94 complete mission scenarios over 26,356
frames, and 154 further threshold, handoff and lifecycle cases. The latter
include 26 additional complete returns and three executable-reset handoffs.

The mission's placement setup now matches all 1,492 bytes and its original
80-byte frame. It preserves player and
actor positioning, terrain-height selection, objective-specific targeting,
motion fallback, AI assignment, pickups and enemy counting. Its separate packed
patrol decoder matches all 528 bytes, and the retained empty inventory initializer
matches eight bytes. T2's patrol records encode movement and facing/wait commands;
the decoder preserves scratch clearing, live count reads and the partly unwritten
sentinel. Checks pass 789 scalar patrol cases, 1,024 placement cases, 36 live-boundary
cases and four generated-route lifetimes with 320 actual AI ticks. Another 14
complete mission runs / 3,167 frames execute placement, decoding, AI assignment,
allocation and patrol cleanup through the loop's actual calls. Actor construction,
motion/equipment changes and pickup creation remain supplied, as do the earlier
mission resource/device/rendering boundaries. This is owned instruction evidence,
not ordinary play or complete actor/resource recovery.

The complete actor constructor and six motion setup routines add 4,232 exact
text bytes. Trial creation loads missing models, propagates matching-name caches,
adjusts the trial-specific body sizes and remaps voice bank sixteen to eight.
The model/texture loader now matches all 896 bytes and its original 128-byte
frame. Reusing the loaded resource pointer for archive entries recovers the
final model/header registers, preserving the freed-temporary header reads.
Its historical companion checks cover 432 constructions,
85 texture/model cases, six reset cases, twenty live-boundary cases and 27 motion
transitions. Fourteen complete mission runs / 3,167 frames now execute the existing
player-initializer draft, all four real constructors, model loading, motion setup,
AI assignment, collision registration, placement and patrol cleanup. Each then
executes the next allocation to verify arena reclamation. Actor reset deliberately
retains actor/model allocations and registry pointers while clearing count/caches;
mission exit resets the allocation marker, and the next allocation reinitializes
the arena. Disc replies, GPU transport, terminal equipment, world simulation,
terrain resources, HUD and presentation remain supplied. These are instruction
fixtures and do not establish rendered output or ordinary play.

The mission-resource companion now carries loaded theme archives through actual
map decoding, lighting, sixteen generated meshes, object placement, collision
publication, visibility/screen sampling, actor creation and mission cleanup.
Four complete missions / 822 frames cover success and failure in two themes with
both packed and separate actor resources, using 61 independently linked source
units. All 1,025 collision nodes in each mission
remain published; theme/model/mesh/scratch allocations are released while the
three object arrays deliberately survive until arena reclamation. The retained
collision-map pointer is also checked. Two eight-byte map-effect entry/cleanup
functions now match: trial retains these calls as empty bodies. Disc replies,
projection results/GPU transport, final object/model drawing, world simulation,
HUD, effects and devices remain supplied. These are owned CPU lifetimes, not
ordinary-play or rendered-output evidence.

Its separate actor-update source preserves trial-specific water avoidance and
post-animation distance culling; 1,103 update/module-handoff cases pass. The three
trial overlays share the verified 800cc2c8 load slot, and actor input processing
is called in `trial/datamng.bin`. That overlay now contains **47 matching C
functions / 24,268 text bytes in 42 units**, plus six read-only initializer bytes.
Its **21,299 matching data bytes** include 112 actor definitions plus sentinel,
63 model names, 84 previously catalogued motion-registration tables, two
unassigned tables, seventeen empty registrations, stealth events and weapon timing.
They also include the thinking/combat tables, initial radar/perception state,
patrol angles and combat settings. Thirty-one data-only units own 21,291 bytes;
equipment and thinking setup each own a four-byte initial pointer.
Shared main-game tables are reused only
where the trial bytes agree. Story and boss registrations, health, equipment
and model choices retain trial differences; birds deliberately select the shared
idle table. The bounded motion-table region at 800d44d4..800d869c now has complete
matching C ownership. The unassigned tables retain a main-game Tora registration
with six additional actions and a duplicate civilian registration. No actor-catalog
entry selects either table or the additional empty records; their intended actor
assignments remain unresolved.
The matching functions cover AI assignment, controller wrappers, alert/radar
helpers, steering, wandering, watch/investigation/fleeing, combat dispatch,
blade/unarmed/heavy and ranged/dog combat,
pursuit and terrain sampling. Trial assignment omits the main game's map/difficulty
overrides; sleep, approach, home guarding, flanking and confusion retain their empty trial
bodies. The separate trial patrol routine preserves escort following, alert turns,
distant-player calls and ledge avoidance. Route input preserves reverse traversal,
animation-loop waits, retained distance calls and left-first hazard avoidance;
lost-target waiting retains trial mission retargeting. Its inventory has fifty
identified boundaries, all reviewed: 47 exact C and three complete drafts.
Four retained return-zero entries still have unresolved semantic names.
The input draft is 16 bytes shorter than the 6,292-byte original, with the remaining
difference confined to an unused radar read and its branch. The 312-byte player
initializer differs only in eleven stack-offset instructions (40-byte frame
versus the original 232). Sight reuses the main draft and
differs only in stack offsets; chase and victory share the exact main C source.
Corpse reaction now matches all 708 bytes, including its saved registers.
Corpse discovery now matches all
1,168 trial bytes, including the original 96-byte frame and complete epilogue.
Trial corpse behavior removes the main kind-6a..6e exemptions and resumes
looking around without the main random idle selection.
The overlay checker passes 2,406 owned cases, including independently relocated
C, the actual trial RNG, escort/patrol edges and a carried sentry sequence.
The input draft separately passes 930 cases covering copied-actor perception,
trial detection rules, forced input and carried pad history. Another 1,439 cases
execute route input, waiting and initialization, including carried patrol ticks,
original division traps and independently linked source. Actor creation is
supplied; the actual AI assignment body runs. The separate AI and input fixtures
retain their supplied action/voice, controller/file, route-input and sight/terrain
boundaries. Another 4,661 combat cases cover the shared melee controllers, the
trial's empty item chooser and carried weapon dispatch, using actual chase,
combo, command, steering and RNG code. Another 1,404 perception cases check
all five new drafts, empty entries and carried victory state; terrain rays and
nearby cover remain supplied boundaries. These checks do not establish ordinary play.
This is a partial engine set; the complete trial/editor boundary inventory,
trial-specific logic and modules remain open.
The earlier map-building helper increment in `trial/mapmake.bin` had **seventeen matching C functions /
8,572 text bytes**: map packing, actor-kind/free-placement lookup, terrain-variant application
and cycling, cursor coordinates, two vector rotations, packed patrol traversal,
patrol validation, camera updates/controls, cursor movement, input remapping and
tool dispatch and complete terrain/patrol editing. At that point its inventory had 42 provisional entries,
twenty-one reviewed. The historical checks compared original, rebuilt and independently linked C
across eight full maps, 4,683 actor-kind cases,
1,568 terrain cases, 96 cursor cases, 384 rotations, 416 patrol cases and 48 carried
edit/pack calls. Actual SDK sine/cosine execute. Original unchecked indices,
uninitialized results and write ordering remain intact; the editor loop, resources,
rendering and ordinary play are not covered by these helper checks.
The complete terrain-step predicate is a behavior-checked 1,124-byte draft with
branch-sharing/register differences. It runs independently with exact validation:
7,737 step cases and 96 validation passes / 34,195 real predicate calls
preserve ramp directions, obstacles, unchecked counts and first-invalid-step
truncation. Another 640 remapping and 80 camera cases execute real rotations and
SDK trigonometry; final SDK view publication is supplied.
The complete camera and cursor controllers add 407/2,736 cases, four callback
mutations and 385 carried calls / 313 clamp, sound and view events. These retain
exact button chords, repeat timing, half-cell camera movement, signed wrapping
and equality-only motion stops. Actual clamp/rotation/trigonometry run; sound
and final SDK view publication remain supplied.
Actor placement/editing and the placement-kind search have complete nonmatching
drafts: 1,932 versus 1,956 bytes, and 64 versus 72. Another 3,600 cases and 64
carried calls / 228 ordered events check creation/relocation, mission-dependent
deletion, facing, palette repeat, patrol entry and the real tool dispatcher.
Camera/cursor, route traversal/validation and their helpers execute; those actor-only
checks supply terrain/patrol editing, sound and SDK view publication. The drafts retain
the same-cell relocation bug, full-pool early return and live callback reloads.
These are instruction/state fixtures, not ordinary editor/play evidence.
The terrain-placement predicate adds a complete 1,112-byte draft against 1,120
retail bytes. It retains exact-edge neighbor selection, six placement categories,
occupied-cell/height gates and object compatibility. All 5,845 scalar/state cases
pass without supplied callees. Another 64 carried paint calls execute the original
terrain-editing caller with the independent predicate and variant application:
37 accepted edits, 27 rejections and 164 ordered events agree, including retained
map/brush state. Only sound is supplied in those calls. The complete terrain
controller now matches all 2,444 bytes and passes another 3,732 state cases,
sixteen signed/narrowed palette cases, five sound-callback mutations and 136
carried edit/pack calls / 218 events. Real placement, variant cycling/application
and packing execute with only sound supplied. The controller retains separate
object/terrain layers, stale brush action during cycling, unchecked palette
indices and signed repeat wrapping. These are CPU/source checks; rendered maps
and ordinary editor play remain unverified.
The complete 1,652-byte patrol editor also matches. Another 3,880 command, edge and
capacity cases, 29 callback/narrowed-return cases and 347 carried tool-dispatch calls /
1,392 events preserve packed movement/wait commands, turn-before-step behavior,
undo, actor-mode return and narrowed camera offsets. Actual actor entry, terrain
validation, cursor/camera helpers and route traversal execute; sound and final
SDK view publication are supplied. Five saved edited routes also pass actual
allocation, decoding, 2,560 AI ticks and cleanup. Those ticks supply waypoint-arrival
positions/yaw; they do not establish navigation physics or ordinary editor/play behavior.
Total exact C coverage is **1,167 functions / 550,564 text bytes in 864 units**,
including the 36 existing SDK functions excluded from game-code completion.
Function totals count recovered bodies in each image, including verified shared
functions compiled into more than one executable.
The standalone engine increment contributes 144 game functions / 32,340 text
bytes and 132 switch-table bytes. Complete instruction comparisons, consistent
call/global relocations and exact builds verify the reused source. The existing
input/history/vibration/port, file hash/pack and cleanup fixtures also pass with
each image's bindings and independently linked C; boot additionally passes the
allocator cases. `./dev.sh python3 tools/check_frontend_io.py` repeats these
checks with SDK transport, update latch and RNG seed calls supplied. It does
not establish ordinary menu play, screen rendering or library source recovery.
The standalone menu control increment adds ten matching functions / 2,496 text
bytes, the startup font rectangles and the title's seven layout records.
MENU.EXE now owns 18,132 C text bytes in 54 units, 92 read-only bytes and 70
initialized layout bytes at that earlier increment. The complete 1,268-byte
title controller now also matches through shared movie/menu state. The title source
preserves movie handoffs, release-before-press input, selection limits, signed
copyright fading and inactivity restart. Historical `check_menu_title.py` evidence
covered 368 helper cases, twelve bounded startup/dispatch cases and 78 complete
title sessions / 82,703 presentations against retail, rebuilt and independently
linked C. The layout is relocated and its original copy poisoned. Device/movie
transport and other screen handlers are supplied; this adds no ordinary-play
evidence or SDK source recovery.
66 additional data units own **90,849 initialized bytes**. Thirty GAME
units account for 41,504 bytes in actor, terrain, stealth, AI and item tables,
the 153-record weapon definition table, all 98 model-name strings and the loot
destination indices, plus mission-map markers, colors, scales, layers, reveal
input, mission item unlock placements/selections, campaign sequence/start
tables, three actor command tables, four physical-button mappings and all 33
Hermite spline rows, plus standard/stealth camera poses, mode selectors and
character-specific camera origins, plus 24 map-render and 24 texture-animation rows,
nine story-region overrides and eight visibility windows, plus two mutable model
color banks and their lazy-initialization sentinel, plus nineteen music cues,
35 introduction/training narration cues, their terminators and 24 ambient intervals,
plus all fifteen effect handlers, both weighted particle-burst tables and the
SDK quarter-sine, arctangent, packed rotation, square-root and reciprocal-root
tables, matrix stack/error storage and shared diagnostic return slot, plus the thirteen
movie lengths, seven rank rewards, 36 map/title pairs and both complete pause commands.
Eleven trial data units own its model-color initializer, music catalog, effect
handlers, burst tables, five SDK math tables and matrix stack storage, totaling 24,738 bytes. Twenty-two units own the game
data module's actor, motion, cast, stealth, weapon-timing and loot definitions.
Two event units own 632 bytes of texture layout and event/map selection data.
The actor/AI/item tables' 64 handler references and fifteen effect references per
main/trial image use named functions.
Data units do not increase function counts or text coverage.
Each image passes 192 weighted and 120 directed burst cases with independently
linked C data and consumers; original table reads are rejected. Twenty routing
cases cover all fifteen supplied handlers, changed table entries and live list
links. Another 32 actual dispatcher frames execute four particle constructions,
36 point/rectangle updates and natural removal/reuse, with 272 supplied tiles.
Pool, initializer, integration, transform and removal source execute; projection,
matrix composition, final tiles and the campaign map-effect callback remain
supplied. This adds no rendered-pixel or ordinary-play evidence.
Relocated audio tables pass 510 selections / 2,160 carried calls / 912 XA updates,
880 ambient edge cases and 7,680 carried ticks / 109 supplied key-ons. Seven full
introduction sequences add 4,064 supplied frames with the narration table moved.
Original table reads are rejected; actual XA state, CD-position arithmetic, RNG
and sound arbitration execute. Device replies and introduction resources/input/
presentation remain supplied, so this adds no audible or ordinary-play evidence.
The color banks and actual consumers pass 53 existing model/color cases per image
with the source tables relocated and the original locations poisoned. Each image
also carries seventeen load/color/release calls through 105 actual draw-dispatch
and face-packet calls. Allocation, coordinates, RGB packing, color effects, bank
selection and packets execute; camera matrices, projected vertices and bounded
face COP2 operations remain supplied. These are CPU/source-data checks, not pixels
or ordinary play. The separate color loader remains a nonmatching C draft.
The 980-byte map-engine table block has named rendering flags and palette-animation
fields. Actual resource selection, mission/story loading, drawing, visibility,
streaming and animation consumers pass 2,226 authored-data cases plus 1,664 carried
texture/palette updates. Independent C rejects reads from the original table span
and checks all relocated data and guards. File acquisition, allocation in loader
cases, final drawing/projection and device calls remain supplied; loader animation
setup is checked separately through the real effect pool. These are CPU checks,
not rendered-map or ordinary-play evidence.
The camera tables retain all 44 standard poses, 37 mode selectors, 28 stealth
poses and 21 origins, including vector pads and the idle selector's reads into
the following ready table. Relocated data and actual consumers pass 976 endpoint
cases, 1,024 dispatch cases, 288 carried updates and 568 stealth searches, with
the original tables poisoned. SDK matrix/trig code executes; terrain, model-root,
clip, placement and view/color boundaries are supplied. The complete camera
draft's uninitialized stack-pad discrepancy and ordinary-play validation remain open.
The spline rows retain individually truncated coefficients and the separately
shifted end-tangent contribution. All 132 coefficients agree with independent
cubic formulas. Relocated table/consumer C passes 796 carried fraction seeks
and the existing 1,191 JP clips / 13,213 recorded pose states, alongside the
arithmetic/playback fixtures. COP2 arithmetic and matrix publication use the
existing bounded hooks; this does not establish rendered animation or play.
The input tables preserve newest-first command patterns, explicit sentinels and
the two unused jumping rows. Relocated C data and actual packet/history/command
code pass 808 mapping/analog cases, 155 recognition/injection cases and 200
carried sequences / 4,000 input ticks. Twenty actual ready-controller cases
retain command priority and consumption of a rejected jump command. SDK
transport and the ready status gate are supplied; these are CPU checks.
The weapon sources add 6,298 bytes, preserving attachment slots, trail endpoints,
contact centers/radii, shared names, lazy model caches and the final sentinel.
All 58 weapon groups pass 174 equip/refresh/sheathe steps against original,
rebuilt and independently relocated C data. Repeated body parts retain their
contact slot and receive the last applicable record's center/radius. These
instruction checks use synthetic actors/models and do not establish ordinary play.
The map data adds 456 exact bytes, with all 24 maps and 31 height layers retained,
including duplicate records, zero scale and unchecked traversal beyond the final
height threshold. Another 636 exploration cases and 72 carried updates pass with
independently relocated C tables and the actual item updater. Existing renderer
checks retain their packet, reveal-input and unterminated-search coverage.
Mission item data adds 168 exact bytes for 24 pickup records and 72 map/character
selections, including the separate map-13/Tatsumaru unlock. All 440 placement
cases and 72 collection/recheck/reset lifecycles (326 carried calls) pass with
independently relocated tables and the original table location overwritten.
Actual item/collision ownership, contact iteration, stock/inventory updates,
notification and refresh execute; terrain, drawing, actions, selection and sound
remain supplied. These checks do not establish ordinary play or displayed items.
Campaign data adds 4,210 exact bytes for all 259 sequence records and 33 signed
mission-start entries. Named phase/objective kinds retain explicit success/failure
links, appended records, the final zero record and four unused -1 start entries.
All 6,216 transition cases and 232 complete routing checks pass with relocated C
tables: 9,832 carried phases and 20,420 ordered events. Another 112 checks exercise
all 56 gameplay records' pending/completed objective conditions and target
selection through the actual mission routine. Routing handlers and mission
resource/actor/display calls remain supplied; this is CPU evidence, not ordinary
campaign play.
The remaining spans are preserved from the disc.
This is an initial recovery, not game completion. `config/images.json` records
identities; `config/units.json` records source spans replacing raw coverage. Units default
to C; explicit `kind: "asm"` entries have separate byte/unit totals and never
increase C coverage. Source-kind and ownership checks reject ambiguous options.
The three game modules and trial data/map-building modules use a zero small-data
limit (`-G0`), matching their absolute global accesses; executable sources retain the default
`-G8` profile. The same image setting
applies to builds, standalone matching and independently linked fixtures.
Independent trial fixtures place every declared source unit in a bounded test
arena at `0x81000000`, separate from original game RAM, stack and owned state.
This keeps source growth from overwriting test data. Retail-address builds and
original memory layouts remain unchanged; fixture execution is instruction/state
evidence, with each checker's supplied boundaries documented separately.
Inventory reports retain calls and pointers without function entries, annotating
their containing bodies and declared source-data owners. A same-unit pointer
is evidence for reviewing a local label, not a new function or byte-match claim.
Units may declare an initialized `data` span alongside code or omit the text
`start`/`size` for a separate data source. Every span remains checked for bounds,
overlap and exact size; unowned code/data and runtime relocations are rejected.

```sh
./dev.sh python3 tools/disassemble.py             # local analysis, not committed
./dev.sh python3 tools/inventory.py --ghidra /path/to/jp-current-functions.tsv
./dev.sh python3 tools/disassemble.py game/event.bin
./dev.sh python3 tools/inventory.py --target game/event.bin # separate provisional module inventory
./dev.sh python3 tools/disassemble.py game/datamng.bin
./dev.sh python3 tools/inventory.py --target game/datamng.bin
./dev.sh python3 tools/disassemble.py trial/datamng.bin
./dev.sh python3 tools/inventory.py --target trial/datamng.bin
./dev.sh python3 tools/disassemble.py trial/mapmake.bin
./dev.sh python3 tools/inventory.py --target trial/mapmake.bin
./dev.sh python3 tools/t1_candidates.py ../tenchu-decomp
./dev.sh python3 tools/t1_candidates.py ../tenchu-decomp --instruction-shape \
  --include-sdk --output .build/t1-shapes.json      # weaker proposals; inspect ambiguities
./dev.sh python3 tools/t1_similar.py ../tenchu-decomp # broader, non-identifying sequence search
./dev.sh python3 tools/check_geometry.py          # geometry edges and the wrapped-clamp draft
./dev.sh python3 tools/check_sdk_trig.py          # exact SDK math and movement with relocated quarter tables
./dev.sh python3 tools/check_sdk_atan.py          # complete angle draft/table, direction/distance aliases and patrol AI
./dev.sh python3 tools/check_sdk_rotation.py      # exact SDK assembly, scalar C, packed trig and full fragment callers
./dev.sh python3 tools/check_sdk_euler.py         # YXZ/ZYX assembly/scalar C, live table aliases and complete model lifetimes
./dev.sh python3 tools/check_sdk_matrix.py        # exact matrix assembly, scalar companions, saturation, aliases and game consumers
./dev.sh python3 tools/check_sdk_stack.py         # stack faults/order, transforms, transpose aliases and camera register banks
./dev.sh python3 tools/check_sdk_coordinates.py   # coordinate draft, exact matrix C, identity aliases and live composition
./dev.sh python3 tools/check_sdk_hierarchy.py     # world/screen caches, shared-state aliases and carried model transforms
./dev.sh python3 tools/check_sdk_view.py          # complete camera source, axis/scale aliases and carried model views
./dev.sh python3 tools/check_sdk_graphics.py      # SDK state, projection/order/work controls and complete graphics lifetimes
./dev.sh python3 tools/check_sdk_tim.py           # full TIM parser, overlapping descriptors, malformed lengths and image consumers
./dev.sh python3 tools/check_sdk_sprite.py        # complete sprite/link drafts, overlapping packets, relocated SDK state and HUD consumers
./dev.sh python3 tools/check_sdk_background.py    # background packets, scalar scaling, overlapping inputs and carried game background lifetimes
./dev.sh python3 tools/check_memory.py            # allocator transitions and payload preservation
./dev.sh python3 tools/check_files.py             # hashes, pack lookup, read setup and cleanup
./dev.sh python3 tools/check_file_pack_load.py    # complete pack-loader draft, ownership, reserve gate and relocation
./dev.sh python3 tools/check_file_pack_load.py --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_volume.py            # original versus nonmatching lookup draft
./dev.sh python3 tools/check_volume.py --disc /path/to/disc.cue
./dev.sh python3 tools/check_pad.py               # pad lifecycle, analog input, history and vibration
./dev.sh python3 tools/check_input_tables.py      # four real button maps, actor commands, carried packet/history sequences and ready selection
./dev.sh python3 tools/check_system.py            # both images: live cleanup/handoff, save defaults and actual fatal menu
./dev.sh python3 tools/check_debug_menu.py        # complete debug-menu draft, scrolling, repeat, title cache and aliased state
./dev.sh python3 tools/check_debug_menu.py --target trial.exe
./dev.sh python3 tools/check_graphics.py          # TIM palettes, sprites, bundles and loading sequence
./dev.sh python3 tools/check_backgrounds.py       # texture cells, allocation failures, draw dispatch and disposal
./dev.sh python3 tools/check_graphics_init.py     # view/page setup, retained state and initial presentation
./dev.sh python3 tools/check_actor_placement.py   # placed actor construction, route conversion and actual allocation lifecycle
./dev.sh python3 tools/check_actor_placement_lifecycle.py # reset/removal order, registry swaps and retained patrol allocation
./dev.sh python3 tools/check_actor_placement_edit.py # slot insertion, camera-relative nearest lookup, route ownership and aliased point edits
./dev.sh python3 tools/check_actor_placement_menu.py # retained route formatting, live thinking labels and overlapping menu outputs
./dev.sh python3 tools/check_actor_layout.py     # complete import/export, aliased buffers and actual actor replacement lifetime
./dev.sh python3 tools/check_actor_layout.py --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_mission_scenario.py  # data-module initialization, scenario dispatch, description quad and periodic arrows
./dev.sh python3 tools/check_equipment_description.py # BIOS glyph rasterization, missing fonts, truncated text and carried prepare/draw cycles
./dev.sh python3 tools/check_equipment_selection.py # complete selector, stock/loadout, inherited history, presentation and callback changes
./dev.sh python3 tools/check_equipment_selection.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_mission_training.py # complete training, course entry/exit, actions, captions, guards and animated marker
./dev.sh python3 tools/check_mission_actors.py    # complete nonmatching loader, cast filtering and file/actor lifecycle
./dev.sh python3 tools/check_mission_actors.py --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_presentation.py      # packet overflow, frame timing, live page changes and ordering chains
./dev.sh python3 tools/check_presentation.py --trace /path/to/existing/updates.ram.gz
# Optional --capture-reader /path/to/tenchu-shinobi-gaisen-pc/tools/retail-capture/inspect_trace.py
./dev.sh python3 tools/check_motion.py            # spline arithmetic, masks and playback transitions
./dev.sh python3 tools/check_spline_data.py       # exact basis data, all fractions and independent motion C; optional --private pose records
./dev.sh python3 tools/check_trial_engine.py      # shared trial engine, target GP/data, owned state and independent C
./dev.sh python3 tools/check_trial_io.py          # trial pad lifecycle/history/vibration, packs and carried CD-read states
./dev.sh python3 tools/check_trial_models.py      # trial allocator, models/sprites, color variants and carried draw dispatch
./dev.sh python3 tools/check_trial_audio.py       # trial sound banks, cooldown/panning and carried XA seek/retry/playback
./dev.sh python3 tools/check_trial_graphics.py    # trial TIM/background lifetimes, presentation policy and relocated DMA chains
./dev.sh python3 tools/check_trial_effects.py     # trial pool/list quirks, scratchpad dispatch and carried texture packets
./dev.sh python3 tools/check_trial_screen.py      # trial resource/template ownership, screen blends and initialized packet chains
./dev.sh python3 tools/check_trial_particles.py   # trial particles, primitive packets and carried weapon trails
./dev.sh python3 tools/check_effect_data.py       # relocated effect handlers/bursts and actual particle lifetimes in both images
./dev.sh python3 tools/check_trial_sprites.py     # trial sprite motion, constructors, RNG and retained empty smoke callback
./dev.sh python3 tools/check_trial_weather.py     # trial rain/snow/thunder and carried weather dispatch
./dev.sh python3 tools/check_trial_surfaces.py    # trial blood, impact particles, water and carried surface dispatch
./dev.sh python3 tools/check_trial_scene_effects.py # trial quads, fragments, sparks, ambient emitters and carried dispatch
./dev.sh python3 tools/check_trial_geometry.py    # trial line/projected geometry, story/screen sprites and carried dispatch
./dev.sh python3 tools/check_trial_items.py       # trial inventory, notifications, pools, motion, drawing and carried selection
./dev.sh python3 tools/check_trial_projectiles.py # trial aiming, blade/grapple launch, exact ropes/controller and lifetimes
./dev.sh python3 tools/check_trial_item_update.py # trial resource draft, exact dispatch/teardown and dispatched grapple lifetimes
./dev.sh python3 tools/check_trial_pickups.py # trial construction, carriers, dropping and executable/module dispatch sequences
./dev.sh python3 tools/check_trial_blades.py # trial blade drafts, collision/trails, AI alerts and real item dispatch
./dev.sh python3 tools/check_trial_blades.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_trial_caltrops.py # trial scatter draft, exact control, real dispatcher and four-item recycling
./dev.sh python3 tools/check_trial_caltrops.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_trial_colored_rice.py # trial placement, collection, stale/reused reservations and real dispatch
./dev.sh python3 tools/check_trial_colored_rice.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_trial_arrows.py # trial constructor variants, bone embedding, expiry and real dispatch
./dev.sh python3 tools/check_trial_arrows.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_trial_traps.py # spear/cloud/gun lifetimes, real dispatch, recycling and trial AI alerts
./dev.sh python3 tools/check_trial_traps.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_trial_actors.py      # trial actor actions, recovery, jump, wall/ledge and body collisions
./dev.sh python3 tools/check_trial_actor_controls.py # trial standing/crouching, status, stealth, item entry and carried state dispatch
./dev.sh python3 tools/check_trial_actor_states.py # trial swim/fall/item/death, disabled helpers and death-to-pickup dispatch
./dev.sh python3 tools/check_trial_water.py # water transitions, disabled healing and actual swimming/death/drop handoff
./dev.sh python3 tools/check_trial_actor_combat.py # exact trial hurt, attack drafts, clashes and knockback-to-pickup dispatch
./dev.sh python3 tools/check_trial_damage_ledge.py # exact damage/ledge entry, revival quirks, actual traps and lethal-hit-to-pickup dispatch
./dev.sh python3 tools/check_trial_physics.py # complete physics draft, real terrain queries and carried damage/death/item integration
./dev.sh python3 tools/check_trial_activation.py # exact corpse/population policy and actual collision-body lifetimes
./dev.sh python3 tools/check_trial_actor_update.py # trial water/visibility rules, callback ordering and module handoff
./dev.sh python3 tools/check_trial_ai.py           # trial overlay AI, original RNG, carried state and independent C
./dev.sh python3 tools/check_trial_input.py        # complete trial input draft, copied-actor sight and carried inputs
./dev.sh python3 tools/check_trial_routes.py       # trial route/reversal/waits, player initialization and independent source
./dev.sh python3 tools/check_trial_combat.py       # shared trial melee, empty item chooser, RNG and carried weapon dispatch
./dev.sh python3 tools/check_trial_perception.py   # historical trial perception, chase and victory fixture
./dev.sh python3 tools/check_story_motion.py      # event motion callers, tangents/interpolation, live joints and aliased outputs
./dev.sh python3 tools/check_story_camera.py      # camera playback gates, real SDK matrix calls and reference-view submission boundary
./dev.sh python3 tools/check_story_reset.py       # retained control reset, live records and real spline tangents
./dev.sh python3 tools/check_story_actors.py      # actor/sprite dispatch, shadows/attachments and real-motion integration
./dev.sh python3 tools/check_story_loading.py     # resource/cache initialization, scene phases and map lookup
./dev.sh python3 tools/check_story_playback.py    # complete loop/cleanup, XA catch-up, inputs, picture fades and campaign exits
./dev.sh python3 tools/check_story_playback.py --private /path/to/existing/tenchu2-campaign-20261108 # saved JP exit traces with retail presentation
./dev.sh python3 tools/check_story_commands.py    # command draft, exact draw/step, live cursors, portraits and captions
./dev.sh python3 tools/check_story_faces.py       # facial cycles/uploads, TIM/palette edges and real-pool actor flames
./dev.sh python3 tools/check_story_captions.py    # caption packing, glyph conversion/placement/uploads and drawing draft packets
./dev.sh python3 tools/check_story_resources.py   # texture archives, character/object drafts, sprites, clothing and portraits with real allocation/model/TIM code
./dev.sh python3 tools/check_story_resource_data.py # relocated event texture/map C data, complete consumers, live changes and unchecked table reads
./dev.sh python3 tools/check_story_commands.py --volume /path/to/TENCHU2/VOLUME.DAT \
  --private /path/to/existing/tenchu2-campaign-20261108 # existing JP overlay/facial records with independently linked facial C
./dev.sh python3 tools/check_story_motion.py --volume /path/to/TENCHU2/VOLUME.DAT \
  --capture /path/to/jp-story-motion-oracle.jsonl # existing JP motion states through retail/recovered actor callers
./dev.sh python3 tools/check_story_loading.py --volume /path/to/TENCHU2/VOLUME.DAT \
  --capture /path/to/jp-story-motion-oracle.jsonl # the same 145 JP events through the recovered resource loader
./dev.sh python3 tools/check_motion_setup.py      # library relocation, registries and selection
./dev.sh python3 tools/check_actor_registry.py    # all campaign actor/motion tables, casts, cache rebinding and playback
./dev.sh python3 tools/check_models.py            # model construction, coordinates and color tables
./dev.sh python3 tools/check_model_draw.py        # projection gates, sprite scaling and draw dispatch
./dev.sh python3 tools/check_ordering.py          # handwritten DMA-chain compaction
./dev.sh python3 tools/check_model_vertices.py    # CPU projection and batched GTE clipping/lookahead
./dev.sh python3 tools/check_model_faces.py       # face packets, fog, subdivision and ordering links
./dev.sh python3 tools/check_model_pipeline.py    # trial projection/packets/spline source, RAM/scratchpad handoffs
./dev.sh python3 tools/check_model_pipeline.py --target game.exe  # shared main renderer/source regression
./dev.sh python3 tools/check_model_color_data.py # owned main/trial color banks, lazy model setup, effects and actual face packets
./dev.sh python3 tools/check_gpu_packets.py       # effect packets, DMA links, overlap and work-buffer advancement
./dev.sh python3 tools/check_texture_effects.py   # animated VRAM copies, scroll splits and optional JP scroll replay
./dev.sh python3 tools/check_texture_effects.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_quad_effects.py      # quad dispatch, wind particles and optional JP paper-state replay
./dev.sh python3 tools/check_quad_effects.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_paper_effects.py     # paper construction, phase transitions and complete JP paper replay
./dev.sh python3 tools/check_paper_effects.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_ambient_effects.py   # ambient terrain selection, RNG and actual ripple/impact emitters
./dev.sh python3 tools/check_effect_resources.py # effect templates, archive loading, TIM uploads and repeated setup
./dev.sh python3 tools/check_effect_geometry.py  # line trails, world-space lines, four-point quads and actor-shadow geometry
./dev.sh python3 tools/check_fragment_effects.py # fragments, initializer draft, matrix motion, packets and complete lifetime
./dev.sh python3 tools/check_map_resources.py     # map texture selection, archive upload and cleanup
./dev.sh python3 tools/check_map_models.py        # map cache allocation/compaction, model rebasing, release and animations
./dev.sh python3 tools/check_map_data.py          # authored render/animation/override/window tables and independent actual consumers
./dev.sh python3 tools/check_map_object_loading.py # complete object loader, file variants, records and real resource lifecycle
./dev.sh python3 tools/check_map_objects.py       # object registration/removal, flame contacts, dispatch and resource cleanup
./dev.sh python3 tools/check_map_object_contacts.py # breakables, doors, contact actions and action lookup
./dev.sh python3 tools/check_map_object_presentation.py # object screen bounds and ambient sound timing
./dev.sh python3 tools/check_map_object_drawing.py # static object culling, model transforms and complete screen handoffs
./dev.sh python3 tools/check_map_object_sprites.py # placed sprite animation, flame registration and contact lifecycle
./dev.sh python3 tools/check_map_object_dynamic.py # dynamic collision/drawing and complete breaking-model lifecycles
./dev.sh python3 tools/check_map_object_remnant.py # remnant geometry, paired resource cleanup and aliased face blend bits
./dev.sh python3 tools/check_map_object_actions.py # door timers, terrain collapse, rolling objects and repeated action sequences
./dev.sh python3 tools/check_trial_map_contacts.py # trial contacts/actions, frame dispatch and array cleanup
./dev.sh python3 tools/check_trial_map_rendering.py # trial drawing, registration, visibility, flame and remnant lifetimes
./dev.sh python3 tools/check_trial_map_loading.py # trial grid placement, trap selection, action tags and load/free cycles
./dev.sh python3 tools/check_trial_map_terrain.py # trial footprint masks, terrain shading and complete placement-helper integration
./dev.sh python3 tools/check_trial_map_resources.py # trial theme loading, packed-map decoding and both resource cleanup paths
./dev.sh python3 tools/check_trial_terrain_lighting.py # trial height/corner/face lighting, RNG and actual cache construction during theme loads
./dev.sh python3 tools/check_trial_terrain_faces.py # trial face culling/merging and carried theme/build/draw/free lifetimes; chunk geometry supplied
./dev.sh python3 tools/check_trial_terrain_mesh.py # actual trial chunk generation, vertex sharing, face remapping and complete model allocation/free lifetimes
./dev.sh python3 tools/check_trial_terrain_visibility.py # actual chunk culling/screen samples in generated-map lifetimes; RTPT results supplied
./dev.sh python3 tools/check_trial_collision_build.py # actual terrain-node generation, object placement, cell publication, height queries and cleanup
./dev.sh python3 tools/check_trial_terrain_effect.py # trial surface activation, real trap construction/cooldowns and published-map probe handoffs
./dev.sh python3 tools/check_trial_mission.py # complete trial mission-loop draft, objective/pause/failure/cleanup paths and exact actor-lifecycle helpers
./dev.sh python3 tools/check_trial_pause_image.py # actual pause pixels/TIM parsing and complete mission pause/resume/quit/reset callers
./dev.sh python3 tools/check_trial_session.py # complete menu/editor/playtest/session resource lifetimes, font helpers and actual mission handoffs
./dev.sh python3 tools/check_trial_hud.py # health, clock, notices, prompts and carried HUD/resource lifetimes
./dev.sh python3 tools/check_trial_item_hud.py # carrier icons and actual item/numeric handoff through the full HUD
./dev.sh python3 tools/check_trial_placements.py # placement draft, exact packed patrols, actual AI/heap lifetimes and complete mission handoffs
./dev.sh python3 tools/check_trial_mission_data.py # mission reset, objective placements and retained map-decoding/actor-setup handoff
./dev.sh python3 tools/check_trial_menu.py # full menu dispatcher, settings/launch transitions, exact helpers and actual placement resets
./dev.sh python3 tools/check_trial_actor_setup.py # real trial actor/model/motion construction, texture relocation, player initialization and mission arena reset
./dev.sh python3 tools/check_trial_mission_resources.py # theme/CAB/mesh/collision/visibility/actor lifetimes through mission cleanup and arena reset
./dev.sh python3 tools/check_trial_editor.py # map packing, variants, cursor/rotation/patrol helpers and carried edits
./dev.sh python3 tools/check_trial_editor_navigation.py # exact patrol validation, terrain-step draft, input remapping and camera rotation/publication
./dev.sh python3 tools/check_trial_editor_camera.py # complete camera/cursor controls, live callbacks and carried movement/repeat sequences
./dev.sh python3 tools/check_trial_terrain_placement.py # complete placement draft, compatibility masks and carried actual paint-caller checks
./dev.sh python3 tools/check_trial_terrain_edit.py # complete exact terrain editor, live sound mutations and carried edits/packing
./dev.sh python3 tools/check_trial_patrol_edit.py # complete exact patrol editor, carried tool dispatch and edited-route runtime AI/heap lifetimes
./dev.sh python3 tools/check_terrain_effect.py # surface gates, door/rock activation and actual trap launches/cooldowns
./dev.sh python3 tools/check_terrain_effect.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_camera_terrain.py # slope pitch, cardinal/diagonal wall pushes and callback edges
./dev.sh python3 tools/check_camera_terrain.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_camera_smoothing.py # camera interpolation, mode settings, aliases and arithmetic traps
./dev.sh python3 tools/check_camera_smoothing.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_camera_clip.py # ceiling limits, camera ray clipping, aliases and arithmetic
./dev.sh python3 tools/check_camera_clip.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT --endpoint-draft # also checks the nonmatching transform candidate
./dev.sh python3 tools/check_camera_stealth.py # preferred poses, seven-angle search, RNG and live reads
./dev.sh python3 tools/check_camera_stealth.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_camera_update.py # initialization, overlapping position copies, null owner and color restoration
./dev.sh python3 tools/check_camera_update.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
# Add --update-draft to diagnose the nonmatching dispatcher; it currently reports failure.
./dev.sh python3 tools/check_camera_data.py # relocated poses/mode tables/origins, actual transforms and carried camera dispatch
./dev.sh python3 tools/check_hud.py # health slots, signed digits, drawing edges, callback changes and division traps
./dev.sh python3 tools/check_hud.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_item_hud.py # item-strip traversal, selection gates and notification expiry
./dev.sh python3 tools/check_item_hud.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_campaign.py # sequence routing, retries, save handoff and event-module wrapper
./dev.sh python3 tools/check_campaign.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_campaign_data.py # all 259 sequence rows, complete routing and every gameplay objective with relocated C tables
./dev.sh python3 tools/check_campaign_screen_data.py --private /path/to/existing/tenchu2-campaign-20261108 # relocated title/movie/reward tables through complete consumers
./dev.sh python3 tools/check_game_entry.py # complete main draft, saved selection, resume scans, campaign and menu handoff
./dev.sh python3 tools/check_movie_sequence.py # frame/input gates, overlay calls and graphics/map storage restoration
./dev.sh python3 tools/check_movie_stream.py # full game movie streaming control, retries, slice/buffer arithmetic and cleanup
./dev.sh python3 tools/check_introduction.py # title/narration, columns, audio/input/fades and retained resource behavior
./dev.sh python3 tools/check_introduction.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_mission_failure.py # complete failure screen, input/fade gates, timeout and resource lifecycle
./dev.sh python3 tools/check_mission_loading.py # glyph conversion, aligned uploads, recursion and cached-image cleanup
./dev.sh python3 tools/check_mission_loading.py --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_mission_prepare.py # complete preparation draft, carried state, title I/O and buffer selection
./dev.sh python3 tools/check_mission_prepare.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_mission_results.py \
  --private /path/to/existing/tenchu2-campaign-20261108 # results draft, scoring/rewards, grayscale rows and input exits
./dev.sh python3 tools/check_mission.py # complete mission lifecycle, pause commands, objectives, music and carried state
./dev.sh python3 tools/check_mission.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_pause_command_data.py # relocated healing/power tables, complete mission/TIM source and carried pause sessions
./dev.sh python3 tools/check_actor_activation.py # packet budget, actor partitions, home resets and collision reactivation
./dev.sh python3 tools/check_actor_activation.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_item_pool.py # item ownership, oldest-slot reuse and complete pickup creation/release
./dev.sh python3 tools/check_item_resources.py # mission item textures/models, archive lifetime, reveal state and pool teardown
./dev.sh python3 tools/check_mission_map.py # nonmatching map overlay, reveal command, packet chains and coordinate limits
./dev.sh python3 tools/check_mission_map_data.py # all 24 maps/31 layers with relocated C data and carried exploration
./dev.sh python3 tools/check_item_motion.py # item landing/wall/water arithmetic, both rotation orders and aliased model copies
./dev.sh python3 tools/check_pickup_control.py # pickup collection, ownership, settling and selection-refresh boundaries
./dev.sh python3 tools/check_item_selection.py # inventory search, cursor/highlights and complete refresh
./dev.sh python3 tools/check_item_aim_trace.py # aiming terrain traversal, node skips, normalization and traps
./dev.sh python3 tools/check_grapple_aim_trace.py # exact grapple targeting, material gates, real terrain and carried aiming dispatch
./dev.sh python3 tools/check_grapple_launch.py # grapple launch, original steering/basis arithmetic and state helpers
./dev.sh python3 tools/check_grapple_control.py # exact travel/rope helpers and complete launch-to-removal sequences
./dev.sh python3 tools/check_blade_launch.py # shuriken/kunai basis, collision/trail allocation and pool recycling
./dev.sh python3 tools/check_blade_control.py # complete shuriken/kunai drafts, impacts, trail lifetime and pickup handoff
./dev.sh python3 tools/check_blade_control.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_caltrops.py # four-item spawn draft, settling, contact removal and ownership
./dev.sh python3 tools/check_caltrops.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_item_mine.py # terrain placement/refunds, triggering and expanding blast lifetime
./dev.sh python3 tools/check_healing_rice.py # retained rice placement, live terrain replies and pickup-handler/recycling transitions
./dev.sh python3 tools/check_colored_rice.py # five-color reservations, refunds and owner collection
./dev.sh python3 tools/check_colored_rice.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_explosives.py # grenade launch/control, fuse/RNG and blast lifetime
./dev.sh python3 tools/check_explosives.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_smoke_bombs.py # placement/wall launch, control and smoke-volume lifetime
./dev.sh python3 tools/check_smoke_bombs.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_poisoned_rice.py # full rice launch/control, nearest-target rays and poisoning/collection
./dev.sh python3 tools/check_poisoned_rice.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_sleeping_bombs.py # launch/control, contact stopping and complete gas lifetime
./dev.sh python3 tools/check_sleeping_bombs.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_poison_darts.py # launch, complete controller draft, range limits and projected trail ownership
./dev.sh python3 tools/check_poison_darts.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_fire_arrows.py # complete aiming, flame drawing, submerged handoff and contact/blast lifetimes
./dev.sh python3 tools/check_fire_arrows.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_arrows.py # ownerless/flag-variant launches, cached-bone embedding and full embedded lifetimes
./dev.sh python3 tools/check_arrows.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_guns.py # muzzle/target traces, endpoint placement and delayed contact/impact lifetime
./dev.sh python3 tools/check_guns.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_invisibility.py # concealment, projected trails, face flags and complete expiry
./dev.sh python3 tools/check_invisibility.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_confusion_powder.py # surface placement, cached emission and full collision lifetime
./dev.sh python3 tools/check_confusion_powder.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_teleport.py # nearest eligible targets, activation and delayed relocation lifetime
./dev.sh python3 tools/check_teleport.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_fire_breath.py # breath waves, actual child blasts, expansion and full lifetimes
./dev.sh python3 tools/check_fire_breath.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_status_cloud.py # spit/trap variants, expanding collision and complete cloud lifetimes
./dev.sh python3 tools/check_status_cloud.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_spear_traps.py # spear/poison-variant construction, reversal, contacts and full lifetimes
./dev.sh python3 tools/check_spear_traps.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_resurrection.py # return markers, decoy/voice/fade phases, streaming wait and complete expiry
./dev.sh python3 tools/check_resurrection.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_item_update.py # item dispatch, held models, aim feedback and explored-map marking
./dev.sh python3 tools/check_item_unlock.py # mission unlock placement, player collection, saved stock and recycling
./dev.sh python3 tools/check_mission_item_data.py # all 72 map/character selections and carried unlock lifecycles with relocated C tables
./dev.sh python3 tools/check_map_draw.py          # world renderer, stack/dispatch/color state and actual cleanup
./dev.sh python3 tools/check_map_screen.py        # 36 samples, screen acceptance and complete culling handoffs
./dev.sh python3 tools/check_map_culling.py       # full view windows, distance gates and projection dispatch
./dev.sh python3 tools/check_map_visibility.py    # nearby-model marking, grid rounding and neighbor fallback
./dev.sh python3 tools/check_map_cells.py         # full streaming updater, file retries/cache cycle and XA handoff
./dev.sh python3 tools/check_map_streaming.py     # streaming audio fades, XA controls and callback order
./dev.sh python3 tools/check_xa.py                # complete XA archive/track/playback lifecycle and CD/SPU boundaries
./dev.sh python3 tools/check_audio_tables.py      # relocated music/narration/ambient data and actual consumers
./dev.sh python3 tools/check_audio_bank.py        # mission bank ownership, sample transfer, volume/reverb and audio lifecycle
./dev.sh python3 tools/check_map_loading.py       # complete matching mission initializer, backgrounds and resident-cell loading
./dev.sh python3 tools/check_map_story.py         # complete story initializer draft, EVT bounds and resource overrides
./dev.sh python3 tools/check_map_effects.py       # map selection, ambient RNG and effect/stack dispatch
./dev.sh python3 tools/check_screen_effects.py    # fade patterns, color overlays and framebuffer-blend timing
./dev.sh python3 tools/check_actor_setup.py       # bone dimensions, actor creation and shared caches
./dev.sh python3 tools/check_actor_helpers.py     # all loot definitions/RNG, texture classes and collision lifecycle
./dev.sh python3 tools/check_collision_iterator.py # matching collision registration, generation, iteration and nearby queries
./dev.sh python3 tools/check_collision_iterator.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_resources.py   # two-pass loads, model aliases and texture placement
./dev.sh python3 tools/check_actor_queries.py     # actor lookup, radius/cone edges and stable ties
./dev.sh python3 tools/check_actor_recovery.py    # recovery, defeat statistics and optional JP scene replay
./dev.sh python3 tools/check_actor_ledge.py       # ledge entry/control edges and optional JP ledge replay
./dev.sh python3 tools/check_audio.py             # ambient timing/RNG, sound, voice banks, rumble and optional JP audio replay
./dev.sh python3 tools/check_relative_audio.py    # explicit-reference voice distance, camera pan and SDK traps
./dev.sh python3 tools/check_relative_audio.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_damage.py      # hit resolution, parries, resurrection and optional JP damage replay
./dev.sh python3 tools/check_actor_thinking.py    # AI assignment, controller entry points and optional JP assignment replay
./dev.sh python3 tools/check_actor_idle.py        # look-around, wander, sleep, watch and optional JP idle replay
./dev.sh python3 tools/check_actor_patrol.py      # patrol routes, turns, pauses and optional persistent JP patrol replay
./dev.sh python3 tools/check_actor_status.py      # historical alert/radar/victory fixture and optional JP status replay
./dev.sh python3 tools/check_actor_ai_helpers.py  # historical movement, alert, command and chase fixture
./dev.sh python3 tools/check_actor_sight.py       # sight draft, timing/range/stance edges and optional JP sight replay
./dev.sh python3 tools/check_actor_sight.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_notice.py      # historical bait/corpse fixture and optional JP corpse replay
./dev.sh python3 tools/check_actor_notice.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_bait.py        # full bait AI draft and optional JP bait replay
./dev.sh python3 tools/check_actor_bait.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_alert_programs.py # investigate, flee, confusion, combo and corpse-reaction draft
./dev.sh python3 tools/check_actor_alert_programs.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_combat.py # combat tactics, items and all weapon programs
./dev.sh python3 tools/check_actor_combat.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_search.py # waiting, pursuit, terrain detours and search transitions
./dev.sh python3 tools/check_actor_search.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_input.py # full AI dispatcher, counters, terrain/input overrides and ABI
./dev.sh python3 tools/check_actor_input.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_navigation.py # player distance and alternating surroundings samples
./dev.sh python3 tools/check_actor_navigation.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_standing.py # normal/ready controls, guard/dash/carry and burning/poison/confusion
./dev.sh python3 tools/check_actor_standing.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_crouch.py # crouch, wall entry, carry, vector and pickup queue checks
./dev.sh python3 tools/check_actor_crouch.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_start.py # jump initiation, command priority and motion fallback
./dev.sh python3 tools/check_actor_start.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_jump.py # jump descent, air steering, wall kicks and landing
./dev.sh python3 tools/check_actor_jump.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_swimming.py # shoreline probes, swimming/diving, kicks, grapple and breathing
./dev.sh python3 tools/check_actor_swimming.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_transitions.py # all weapon timings, falls, landings, recovery, spit and floor alignment
./dev.sh python3 tools/check_actor_transitions.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_attack_start.py # attack draft and complete paired stealth setup
./dev.sh python3 tools/check_actor_attack_start.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_attack.py # full attack draft, clashes, projectiles, combos and stealth updates
./dev.sh python3 tools/check_actor_attack.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_hurt.py # exact hurt, recoil, sleep, knockback and death handoff
./dev.sh python3 tools/check_actor_hurt.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_death.py # corpse carrying, drowning, all stealth sequences and collision cleanup
./dev.sh python3 tools/check_actor_death.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_splash.py # water effects, recursive ripples, breathing particles and alert ordering
./dev.sh python3 tools/check_terrain_init.py --volume /path/to/TENCHU2/VOLUME.DAT # collision reset, alternate maps and MCD relocation
./dev.sh python3 tools/check_actor_item_start.py # item initiation/refunds and independent matching consumption C
./dev.sh python3 tools/check_actor_item_start.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_item.py # complete item controller, grapple, aiming, medicine and cancellation
./dev.sh python3 tools/check_actor_item.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_wall.py # wall alignment, sliding, throwing and cover release
./dev.sh python3 tools/check_actor_wall.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_actor_actions.py     # action fallback, overlays, contexts and velocity
./dev.sh python3 tools/check_actor_equipment.py   # all weapon groups, slots, contacts, trails and voice order
./dev.sh python3 tools/check_actor_dispatch.py    # state/falling/water control, breathing and camera/item gates
./dev.sh python3 tools/check_actor_dispatch.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_update.py      # actor tick order, visibility, travel, feet and head tracking
./dev.sh python3 tools/check_actor_update.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_frame.py       # complete actor traversal, draw/shadow ordering and actual trail sampling
./dev.sh python3 tools/check_actor_frame.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_physics.py     # physics draft with independent matching terrain/contact helpers
./dev.sh python3 tools/check_actor_physics.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_terrain_probe.py     # matching probe, scratchpad stack and terrain edges
./dev.sh python3 tools/check_terrain_probe.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_terrain_height.py    # matching height query, MCD cells, masks, slopes and cache
./dev.sh python3 tools/check_terrain_height.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_terrain_rays.py      # matching height/probe/ray/traversal integration and normalization traps
./dev.sh python3 tools/check_terrain_rays.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_effect_pool.py       # ownership, exhaustion and actual trail lifetime
./dev.sh python3 tools/check_water_effects.py     # ripple/spray/splash construction, RNG and eviction
./dev.sh python3 tools/check_water_effects.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_point_effects.py     # particle updates, lifetime, projection gates and transforms
./dev.sh python3 tools/check_point_effects.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_surface_effects.py   # ripples, blood pools, surface geometry, lifetime and fading
./dev.sh python3 tools/check_surface_effects.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_blood_effects.py     # blood motion, terrain contact, lifetime and five draw modes
./dev.sh python3 tools/check_blood_effects.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_blood_spawns.py      # complete blood/impact construction, RNG and pool ownership
./dev.sh python3 tools/check_blood_spawns.py --private /path/to/existing/tenchu2-campaign-20261108 --volume /path/to/TENCHU2/VOLUME.DAT
./dev.sh python3 tools/check_weather.py           # rain/snow setup, density traps, respawning and thunder
./dev.sh python3 tools/check_weather_drawing.py   # complete weather ticks, geometry inputs and drawing gates
./dev.sh python3 tools/check_particle_bursts.py   # weighted bursts, directed spread and aliased inputs
./dev.sh python3 tools/check_sprite_spawns.py     # combat/movement effects, explosions, healing, RNG and pool aliasing
./dev.sh python3 tools/check_sprite_spawns.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_sprite_effects.py    # seven sprite motions, shared images, frame timing and traps
./dev.sh python3 tools/check_sprite_effects.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_weapon_trails.py     # ribbon sampling, signed decay and quad data
./dev.sh python3 tools/check_weapon_trails.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_equipment.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_actions.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_queries.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_actor_helpers.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/check_motion.py --private /path/to/existing/tenchu2-campaign-20261108
./dev.sh python3 tools/match.py src/game.exe/memory.c \
  --address 0x800140bc --size 1516 --gp-extern LastAllocation
./dev.sh python3 tools/match.py src/game.exe/pad_read.c \
  --address 0x80015d38 --size 1160 --gp-extern PadButtonMapping \
  --rodata-address 0x80012088 --rodata-size 28
```

T1 comparisons require its existing exact build and use its compiler relocation
records. The optional instruction-shape pass also allows immediate changes and
reports ambiguity in both directions. Candidate names are never adopted automatically. Generated m2c/Ghidra
output needs review of types, boundaries and arithmetic before entering `src/`.

The inventory reconciles disassembler proposals, optional prior Ghidra exports
and reviewed spans. It retains extent conflicts, gaps and unresolved call/pointer
targets. Its provisional entries are not a completion denominator. The broader
T1 search ranks mnemonic sequences and four-grams, ignores ordinary operands,
preserves GTE command words and reports named-callee differences and alternatives.
It never adopts names or source automatically; search limits are in its report.

`nonmatching/game.exe/file_disc.c` is a reviewed volume-lookup draft. It passes
bounded cache/retry fixtures and 40 resource-path lookups from the Japanese disc,
but its stack layout and some instructions still differ. It is compiled separately
for comparison and does not replace original bytes or increase matching C coverage.

`nonmatching/game.exe/save_state.c` recovers the initial settings, campaign records
and inventory defaults. Complete-buffer fixtures pass, but one byte-array loop
and constant scheduling still differ from the original instructions. Unknown
saved fields retain their offsets rather than speculative names.


`nonmatching/game.exe/model_color_table.c` recovers vertex-color bank loading and
backup. Synthetic conversion and model-construction fixtures agree with retail;
the original's unused 32-byte stack frame and some loop instructions remain
unexplained, so the draft does not contribute to matching coverage.

`src/game.exe/model_part_collision.c` matches all 240 bytes of collision-slot
registration and disabling. It preserves the capacity check before existing-slot
reuse, full new-slot clearing and deferred removal. Nine lifecycle and 45 body
cases pass retail, rebuilt and independently linked matching C.


`src/game.exe/actor_resources.c` matches all 1,524 bytes of model/texture resource
loading. Indexed face/definition traversal and a shared phase selector preserve
the original register allocation and 168-byte frame. Its 120-case fixture checks
caches, pack ownership, six-slot placement and complete GPU-upload call data with
real allocation, model creation, palette parsing and pack relocation.

`nonmatching/game.exe/actor_physics.c` reconstructs integration, terrain/water
responses, fatal falls and ordered actor/prop contacts. Earlier instruction fixtures
compared retail, rebuilt and independent C, executing the draft together with
independently compiled matching terrain height, probe and collision iteration.
All 331 owned edge cases, 17,250 existing JP terrain records and 20,000 existing
JP contact records passed. RNG, direction and velocity executed normally; transforms,
defeat statistics/audio and knockback motion selection were supplied boundaries.
The draft emits the correct 4,416 bytes with 32 differing stack/frame instructions.
Every non-stack instruction now matches. Its 80-byte frame still differs from
retail's 104. It remains outside matching coverage and is not
ordinary-play evidence.

`src/game.exe/collision_iterator.c` matches all 320 bytes of ordered contact-bit
scanning and explicit slot queries. Its fixture passes 317 owned edges and the
existing 1,500 JP collision sequences,
including 89,806 iterator/direct-query pairs. Contact generation is now matching
C in `src/game.exe/collision_compute.c`. The matching nearby-object query in
`collision_nearby.c` preserves its retained origin pointer, 64-tick cache and
wrapped strict bounds. The fixture adds 163 nearby-query cases and replays 52,748
allocation/removal calls plus 19,500 nearby-object calls. Registration, generation,
iteration and nearby queries execute as independently linked C together, agreeing
with retail/rebuilt state throughout. SDK matrix/transform operations remain
supplied boundaries; this does not establish ordinary play.

`src/game.exe/terrain_probe.c` matches all 772 bytes of centre/corner probing, material
transitions, step masks, cache resets and the shared fallback result. Its fixture
passes 371 supplied-height boundaries, 144 synthetic-map cases and all 17,250
existing JP sequential probes across retail, rebuilt and independently linked C,
with matching height queries. The original six scratchpad stack-switch
instructions are retained as 24 bytes of reviewed inline assembly. It is bounded
instruction evidence, not ordinary-play validation.

`src/game.exe/terrain_height.c` matches all 1,392 bytes of `GetTerrainHeight`,
including map-cell and quarter-bucket lookup, cached nodes, signed occupancy
masks, slope interpolation and relative
heights. It passes 921 owned cases and both existing JP terrain datasets. Each
dataset contains 46,000 floor queries, 11,500 rays and 17,250 probes; the search
dataset adds 11,500 traversal cases. Retail, rebuilt and independently linked C
agree, including the original 16-byte frame. Ray/probe/traversal callers execute
with each height implementation, with bounded VectorNormal GTE operations
supplied. Neither dataset is ordinary-play evidence.

`src/game.exe/terrain_ray.c` now matches all 676 bytes of `TraceTerrainRay`,
including signed normalization, the extra postdecrement step, asymmetric water
transitions and backtracking. `src/game.exe/terrain_traversal.c` matches all
1,152 bytes of traversal, preserving the separate traversal count, boundary
skipping and conditional backtracking. The initial miss and blocked paths retain
their separate returns. The shared
fixture passes 809 owned cases, including the SDK's signed-add overflow
exceptions, and both existing JP terrain datasets. Its independent machine runs
all four matching C bodies together: height, probe, ray and traversal. Complete
state and saved results agree with retail and rebuilt code; bounded SDK GTE
operations remain supplied. This is not ordinary-play evidence.


`src/game.exe/model_points.c` recovers the world- and screen-point helpers,
including null-offset fallback, separate shared buffers, retained pads and signed
screen-depth shift/narrowing. The model-drawing fixture adds 108 helper cases
with SDK matrices, transforms and projection supplied as explicit boundaries.


`src/game.exe/actor_defeat.c` matches mission defeat accounting, including
victim/killer attribution, special categories, byte wrapping and stealth-only
script reset. The earlier `KillActor(Actor *, short)` binding is corrected to
`RecordActorDefeat(Actor *, Actor *)`; this routine does not change actor health.
`src/game.exe/actor_recover.c` matches root commitment, recovery action,
motion-mask and pitch/roll resets. Keeping action/speed requests paired inside
each branch, as in T1, resolves the earlier scheduling differences. Its fixture passes 616 owned
recovery cases and all 7,000 existing JP scene operations, executing the original
coordinate-cache routines with the prior bounded MVMVA model. Another 2,304
calls cover defeat statistics and repeated-call wrapping. These are instruction
fixtures, not ordinary-play evidence.

`src/game.exe/actor_ledge.c` matches the hanging controller's 1,252 text bytes
and 68-byte jump table. It preserves lateral input filtering, periodic ledge
checks, release/climb/shimmy priority, camera reset, voice timing and velocity
changes. `src/game.exe/actor_ledge_entry.c` now matches all 2,172 grab-check bytes,
including the three-point fan, diagonal retry, material gates, existing-hang
adjustment and map-23 unlock. It shares source with trial's matching 1,648-byte
variant. Trial uses a terrain-probe local for existing-hang effects; keeping
that declaration in the common function reproduces main's original 120-byte
frame and all 54 previously different stack instructions.

The ledge fixture passes 188 owned entry cases, 312 controller cases and all
32,200 existing JP ledge records (23,000 entry, 9,200 control). Private replay
executes actual terrain queries, motion selection, recovery and movement;
root-position commitment, audio, rumble and tangents retain the prior oracle's
supplied boundaries. It reads the user's MCDs and records in place using
`--private <campaign-directory> --volume <VOLUME.DAT>` and establishes no
ordinary-play claim.

Actor voice selection, positional sound, sound-effect playback and actor rumble
now match exactly (992 text bytes). T2 listens from the camera actor, shares the
model depth limit for audible distance, throttles selected tones per program and
retains signed arithmetic, voice-slot wrapping and SDK error behavior. The audio
fixture passes 1,360 owned cases and all 8,000 existing JP audio operations,
including original ambient calls through the recovered playback function. SPU
key-on/off is supplied; mathematical SDK code and the recovered vibration setter
execute normally. This does not establish hardware output or ordinary play.

`actor_damage.c` now matches the full 6,956-byte damage controller and its
120-byte jump table; `actor_stealth.c` matches the 124-byte eligibility helper.
They preserve item and weapon hit ordering, short arithmetic, parry RNG,
armor/difficulty scaling, drain attacks, death/resurrection, action overrides
and JP mission triggers. The fixture passes 408 damage edge cases, 2,048
eligibility cases and all 41,400 existing JP damage records across 23 maps.
Private replay executes actual terrain, motion selection, movement and RNG;
root publication, effects, feedback and defeat handling retain the existing
oracle's supplied boundaries. Use `--private <campaign-directory> --volume
<VOLUME.DAT>` for those records. Effects and ordinary play remain outside this
fixture's evidence.

AI-program assignment, both controller entries and both empty input programs
match another 564 text bytes and a 72-byte mission table. The assignment fixture
passes 1,848 boundary cases and all 31,104 existing JP records; 66 checks cover
controller selection, analog decoding and the two distinct empty programs.
Human-controller assignment preserves the other three AI slots. Idle and patrol
programs now match; perception, combat, search and complete AI integration remain open.

Alert reset/raising and radar-value calculation match another 440 text bytes.
The reset's six-byte local initializer is rebuilt as compiler small data, with
its separate global duration table and unchecked indexing preserved. Their
fixture passed 80 alert and 180 radar edge cases. The victory program now matches
all 348 GAME bytes and all 352 trial-module bytes, including the frame and return
slots. The earlier draft's 2,400 state/timer cases remain historical evidence.
All 40,000 complete-function
records in the existing JP status oracle pass; its 20,000 dispatcher-fragment
records remain outside this fixture. Action changes are supplied as in that
oracle, while RNG runs directly. These checks do not establish ordinary play.

Five more AI helpers match 476 text bytes: fixed-point movement vector,
flat movement speed, strict signed range check, alert-position publishing and
actor command selection. Chase input now matches all 412 GAME bytes and 432
trial-module bytes, including the original 48-byte frames. The shared helper
fixture historically passed 930 owned cases,
including command-history integration, vector padding, alert/source aliasing,
wrapped arithmetic and chase RNG/steering order. Actual trig, RNG, movement and
pad history execute directly. No ordinary-play claim follows these fixtures.

The complete sight routine is reconstructed in `nonmatching/game.exe/actor_sight.c`.
It emits 1,836 bytes with 37 stack-relative differences: frame 104 instead of
120 bytes; all other instructions match. Its fixture passes 243 owned cases and
all 34,500 existing JP sight records across 23 maps, running actual terrain rays,
height queries and direction/square-root code. Nearby cover retains the prior
oracle's supplied boundary. This draft remains outside matching coverage.

Bait diversion setup and idle-program restoration match another 180 text bytes.
Their 164 instruction checks cover pointer retention, timer resets and the
unbounded low-nibble registry lookup through signed mission-layout indices.
Corpse discovery now matches all 1,212 GAME bytes and 1,168 trial-module bytes,
with shared readable source and the original 96-byte frames. Its old draft's
72 owned cases and 32,200 JP corpse records remain historical fixture evidence;
no runtime check is required for the matching source.

The complete bait program now matches all 1,712 bytes in
`src/game.exe/actor_bait.c`, including its original 80-byte frame. Signed-short
skip/input state, separate ledge/range/water exclusions and live sight-range
reloads recover the original perception, restoration and pursuit instructions.
Its earlier 181 fixture cases and 3,000 JP records remain historical evidence;
no game runtime checks were run for this match.

Investigation, fleeing, confusion and combo-input selection match another 1,240
text bytes. The corpse-reaction draft emits the original 760 bytes with 22
register-allocation differences and remains outside matching coverage. Their
fixture passes 1,290 owned cases, all 100,000 saved JP alert decisions and
12,000 saved JP combo decisions, including watch through the existing matching
code. RNG, steering, item and combo helpers execute directly; action/voice
requests are supplied. These instruction checks do not establish ordinary play.


The complete mission map initializer is reconstructed in
`nonmatching/game.exe/map_load.c` (2,920 bytes, three independent scheduling
word differences). Its 30 owned-state cases cover fog/background construction,
layout parsing, player-centered bounds, resident-cell release/reuse, sequence
exceptions and packed/direct resource paths. Actual model, cache, coordinate,
string and color instructions execute. File acquisition and object initialization
are supplied boundaries; this draft remains outside matching coverage and does
not establish active disc streaming or ordinary play.


Streaming-audio update and XA stop/resume/volume match another 552 text bytes.
The fixture passes 84 control cases and 1,375 fade/delay operations, including
signed wrapping, sequence-dependent busy delays, CD retries and callback-time
state changes. Actual game-level XA controls execute; SDK volume, VSync and CD
commands remain supplied boundaries, without audio-output or ordinary-play claims.

The complete XA archive loader, track selector and playback callback now match
1,104 text bytes and a 20-byte jump table. The master-volume helper adds 56 bytes.
The eight-byte track records, packed BCD times, first-match/sentinel behavior,
seek/error/repeat states and callback registration are named and preserved.
The callback retains its four-byte copy from reply byte five, including the byte
after the eight-byte reply. `check_xa.py` runs all six XA functions and master
volume as independent C, with 25 archive/volume, 22 track-selection, 383 state,
five callback-mutation cases and nineteen persistent lifecycle steps. CD position
arithmetic executes; drive/search/SPU and VSync boundaries are supplied.
This verifies game-side control flow, not streamed sound or ordinary play.

Audio initialization/shutdown, effect volume, reverb and mission sound-bank
loading now match another 808 text bytes and an 88-byte jump table. The loader
preserves mute/close/free order, mono selection, character/menu paths, VAB header
retention and mission-specific reverb. `check_audio_bank.py` passes 234 cases
across retail, rebuilt and independently linked C, including the actual allocator,
complete owned state, callback mutations and a carried audio lifecycle. Formatting
executes; file acquisition, SPU, VSync and cleanup registration remain supplied.
This does not establish audible output, transfer timing or ordinary play.

Mission item initialization, its teardown wrapper and image preparation now match
1,732 text bytes. They preserve texture-archive reads after free, the second free,
item/HUD templates, map-reveal state, model fallbacks/aliases and retained pool
payload. Teardown resets slots without releasing allocations. The resource fixture
passes eighteen image cases and 37 initialization/teardown pairs across retail,
rebuilt and independently linked C, using actual allocator, texture, model and
pool code. File acquisition and GPU submission are supplied boundaries.

The complete mission-map drawing draft in `nonmatching/game.exe/mission_map.c`
has the original 2,084-byte text size and 144-byte frame, with 123 differing
instructions still outside matching coverage. It reconstructs the 300 map tiles,
player arrow, blinking rice markers and timed reveal command. The packet fixture
passes 500 returning cases, three stopped unterminated layer searches and 22
carried command steps across retail, rebuilt and independent draft C. It checks
complete packets, ordering-table links, guarded state and real scalar trigonometry;
no rendered pixels or ordinary play are claimed.


The full map-cell streaming updater now matches 2,384 bytes. Its 171 owned cases,
14 asynchronous read/cache ticks and three XA handoff updates check release
windows, visible-first selection, retries, exhaustion and pending/busy transitions.
The original map-four vertical-cursor underflow is preserved. Actual file-read,
cache/model and XA control code runs through existing supplied CD boundaries;
these checks establish no real disc transport or ordinary play.

The complete GAME.EXE entry point has a behavior-checked draft in
`nonmatching/game.exe/main.c`. Its 360-byte instruction sequence differs only
in six stack accesses/adjustments: the compiler reserves 24 bytes against retail
32. It remains outside matching coverage. Its 100-byte VRAM-clear helper matches.
The entry fixture passes 497 cases across retail, rebuilt and independently linked
main/campaign/clear C, covering saved selection, linear resume scans and wraparound,
runtime initialization, supplied engine calls, campaign dispatch and menu handoff.
Engine initialization, phase bodies, pad/VSync, GPU and launch remain supplied;
this does not establish complete startup or ordinary play.
