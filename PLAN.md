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
hash and remain separate targets. The game and trial module load addresses are
now verified; menu/open movie module addresses still need review.

GAME.EXE recovery is 484 C functions / 276,660 text bytes in 363 units
(481 game-region functions and three SDK math functions),
plus 2,198 bytes of C-generated read-only data, 739 small-data bytes and 22,671
initialized data bytes. Six reviewed handwritten functions
add 8,164 assembly text-section bytes (including a 56-byte dispatch table), counted
separately. Another 33 complete C drafts remain nonmatching. All 520 currently
identified game-region boundaries now have reviewed source; the main SDK/data/
indirect-call audit remains open. Complete rsin/sin_1/rcos source and the 1,025-entry
quarter-sine table match in GAME and TRIAL. Their two original text groups use
pinned GCC 2.7.2, with complete normalized T1/T2 comparison and independent C
execution; game source remains on GCC 2.8.1. The 213,060 scalar and 10,080 movement/
alias cases across both images reject original-table reads from the relocated
source lane. These SDK additions do not reduce the game-region draft count or
add ordinary-play evidence. The complete ratan2 SDK routine now has a separate
380-byte draft against its 372-byte original; its 1,025-entry ratio table matches
in both GAME and TRIAL. Another 70,852 angle, 2,232 direction, 3,072 distance/alias
and 1,211 main patrol cases pass with independently linked source and relocated
data. This adds one reviewed SDK draft per image, not matching text coverage.
The event module adds 35 matching C functions / 19,180 text bytes in
33 units, plus 48 switch-table bytes, for loading/setup, playback/cleanup,
map selection, motion, camera updates, actor dispatch, interpolation, retained
control reset, drawn/skipped presentation, facial animation, image/palette helpers
and actor flames, caption preparation and glyph conversion/placement/upload,
sprite/portrait loading, clothing texture assignment and nested archive upload.
Its playback loop includes 48 reviewed inline scratchpad-stack instruction bytes.
Two event data units own 632 initialized bytes: the adjacent character/sprite
texture layouts and all 142 event/map pairs. Eleven independently linked complete
consumers pass the existing 719 resource cases/twelve-call sequence, 1,140 map
lookups, 150 retail-layout resource cases and 1,408 face-decoder/alias cases with
the C tables relocated and original-table access rejected. Clothing-slot overlap,
first-match lookup, unchecked neighbors and live mutations remain intact; file
acquisition and GPU upload/sync stay supplied, with no ordinary-play claim.
All 39 identified event boundaries now have reviewed C bodies; 35 match.
Command dispatch, caption drawing and object loading
are verified drafts with six, 29 and seven differing instructions,
respectively; the 940-byte character loader draft compiles to 928 bytes.
The separate event inventory has 39 provisional / 39 reviewed entries. Next are
these four remaining event matches, source data ownership and scene integration,
alongside the remaining main game/engine drafts. The game data module now adds
six matching C functions / 5,236 text bytes in six units, plus forty switch-table
bytes: attack-table loading,
equipment-description preparation/drawing, mission scenario dispatch and periodic
arrows and the complete training controller. Its inventory has seven provisional /
seven reviewed boundaries, no gaps or conflicting extents. The complete equipment
selector is the only nonmatching module body: a verified 3,732-byte draft with one
differing instruction. All seven identified bodies now have readable source.
Twenty-two separate data units own 23,905 initialized bytes for 130 actor
definitions, 78 model names, 86 motion registries, 72 mission/character casts,
21 stealth-event sequences and their pointer table, 22 weapon timing overrides
and 47 loot definitions, including their markers/sentinels.
The registry checker executes two library bindings, 2,404 selections and 2,560
carried playback frames with original/rebuilt instructions and relocated C data.
The game movie module adds eleven matching C functions / 1,876 text bytes in
three units, plus eight read-only initializer bytes. All eleven identified
game-specific streaming functions are reviewed and exact; MDEC/VLC SDK code,
module data ownership and actual device/playback validation remain open.
TRIAL.EXE now adds 387 matching C functions / 179,020 text bytes in
276 units (384 game/engine and three SDK math functions), plus 1,658 read-only
switch/initializer bytes and 6,848 initialized
data bytes. It reuses the existing
main-image C sources with verified trial calls, globals and GP, alongside a
separate actor-update variant with trial water/distance rules and allocator
arena constants. The allocator algorithm is shared without source duplication. Its terrain probe
and actor-frame routine each contain 24 reviewed scratchpad-stack bytes; the
effect dispatcher contains another 48.
Its exact 108-byte handwritten ordering-table compactor is counted separately.
File/module loading and polling, packed files, pointer bundles, pad control,
input history/commands, vibration, cleanup registration, motion, terrain, collision,
allocation, model construction/coordinates/drawing, sprites, graphics setup/
presentation, TIM/bundle loading, backgrounds, loading screens, sound-bank loading,
stereo effects, volume/reverb, XA playback, effect allocation/dispatch, resource
initialization, screen blends, texture animation/scrolling, point/rectangle
particles, weapon trails, effect transforms, primitive packets, sprite motion/
dispatch, movement trails, dust/smoke/flame construction, blood/contact/pools,
impact particles, water ripple/spray/splash, rain/snow/thunder, hit sparks, explosions, quads,
line trails, projected/world geometry, story/screen sprites, fragments, ambient
ripple/impact emitters, inventory/selection, notification/image helpers, item
allocation/held models/motion/drawing, aiming, blade/grapple launch, rope/trail
drawing, item dispatch/teardown, pickups/carriers, arrows, spear traps, status
clouds, gun projectiles, camera terrain/smoothing/clipping/selection/setup and
actor controllers are covered;
the full trial boundary census, editor-specific bodies and its modules remain
open. Trial checks pass 1,905 engine and 892 actor cases, including independently
linked C and relocated switch tables; another 1,310 I/O cases check controller
transitions, packs, read retries/completion and cleanup with device/allocation
boundaries supplied. Another 357 model cases execute the actual allocator,
coordinate/rotation code and repeated model lifetimes with projection/polygon
submission supplied. Another 2,416 audio cases execute the actual allocator,
formatting, sine and CD-position arithmetic, with file contents, device calls
and callback registration supplied. Trial banks omit campaign map reverb and
use the trial sound directory. Another 1,631 graphics cases cover ownership,
initialization, presentation and DMA chains with GPU/VSync/file boundaries
supplied. Another 2,786 effect cases check pool/list quirks, scratchpad callbacks,
texture packets and 810 carried ticks through the retail handler table. Trial
dispatch omits campaign map effects. Another 1,585 screen/resource cases execute
real allocation/TIM/template/reset code and SDK screen-packet helpers with file
acquisition and GPU upload/sync supplied. Another 2,725 particle/trail/packet cases
check arithmetic, lifetime, transforms, ring buffers, overlap and DMA links. Two
carried trails execute real pool, scratchpad dispatch and packet writing across
112 ticks and 462 submissions, including final submission before forced removal.
Projection/matrix composition remains supplied. Another 3,005 sprite cases check
construction, RNG, exhaustion, motion, lifetime and division traps, including
fourteen construction calls across 112 scratchpad-dispatch ticks and 2,021
supplied sprite submissions. The trial smoke callback is empty, preserving stalled particle ages;
the dispatcher still removes expired records. Another 12,628 weather cases check
allocation, density/timer traps, RNG, block resets and rain/snow drawing. Six
carried sequences execute 960 actual dispatcher ticks and 42,554 supplied
line/sprite submissions, including disable/enable/clear transitions. Rain clears
the thunder callback in trial; snow retains an existing callback. Terrain,
matrix/projection, final drawing and flash/audio remain supplied boundaries.
Another 6,798 blood/water cases check construction, contact, lifetime, geometry,
RNG, aliasing, eviction and traps, including 180 corpse-pool wrapper cases. Four
carried sequences execute 28 spawns / 1,320 dispatcher ticks / 20,573 submissions,
all contact transitions and natural removal. Terrain, projection/composition,
final drawing and sound remain supplied; wrapper cases supply the model point.
Another 1,435 scene-effect cases cover quads, fragments, ambient emitters and hit
sparks, including 90 actual dispatcher ticks / 2,647 fragment packets / 48 supplied
quad submissions and natural cleanup. Real pool/heap, RNG and SDK matrix math
execute; camera composition, projection, terrain and final quad/sprite submission
remain supplied. The shared 1,720-byte fragment initializer is a separately
executed draft with 30 differing words. Trial's 433 reviewed entries remain a
partial census: 387 matching C, six assembly bodies, 39 game/engine drafts and
one complete SDK draft.
The 348-byte pause-image renderer now matches; 267 scalar/eight live cases and
six complete mission sessions / 920 frames execute it with actual TIM parsing.
GPU upload/sync and other mission boundaries remain supplied. This adds no
ordinary-play evidence.
The complete mission/editor session and eight resource helpers, plus two font
helpers, match 1,188 text bytes and sixteen initializer bytes. Their 164 complete
scenarios, seven live handoffs, 45 resource/font cases and six actual mission
sessions / 1,962 presentation calls pass; menu/editor, acquisition and image/preview boundaries
remain supplied.
Five menu helpers match 352 text bytes and a 28-byte page table. The complete
dispatcher draft emits 2,208 bytes against 2,204 retail bytes, retaining its
120-byte frame. It passes 462 complete CPU sessions / 29,556 supplied page calls /
30,306 supplied presentations, plus 53 helper cases and 21 actual placement resets
within those sessions. All three source switch tables relocate independently;
original-table reads are rejected. Page bodies, acquisition/allocation, drawing
and devices remain supplied, with no ordinary-play or card-transfer claim.
The new-mission data reset matches all 164 bytes. Its objective-placement
initializer is a complete verified draft, with 584 scalar/alias/live-clear cases
and 42 retained reset/map-decoding/actor-setup sequences. Record semantics,
the placement initializer's original frame and ordinary-play verification remain
open; model construction, motion/equipment, pickups and pad replies are supplied.
Executable handoff and fatal-error handling now use exact shared GAME source;
the adjacent save initializer and diagnostic menu reuse complete nonmatching C.
Both images pass ten launch cases, three retained cleanup registrations through
two launches/six callbacks, four complete save resets and six actual fatal-menu
paths, plus 278 menu cases and twenty retained menu sessions per image. Guards,
live callback changes, actual registration/RNG/memset, title comparison/copy and
returning ABI agree across retail/rebuilt/independent C. Fatal checks stop at exit
with the original 24-byte frame intact. Loading, arbitrary callbacks, CD/Exec,
font/pad/presentation and terminal exit remain supplied; no executable transfer
or ordinary-play coverage is added.
Eight HUD bodies now match, with complete initializer/clock drafts each four
bytes shorter than retail. Another 947 owned cases and two division traps pass
retail/rebuilt/independent C, plus 493 carried calls through 484 HUD/failure frames.
Pointer relocation, sprite-template arithmetic and all ten HUD bodies execute;
file/TIM replies, item-strip drawing, final submission and sound remain supplied
in that isolated checker. The 724-byte trial item strip now matches through shared
campaign source plus live carrier-slot drawing. Another 431 scalar cases preserve
selection/notification gates, first-slot overlap and callback-visible reloads.
Another 391 carried calls / 320 full-HUD frames execute actual search/selection,
notifications and 2,155 numeric calls with 15,192 supplied sprite submissions.
The full-HUD check supplies file/TIM replies, final submission and sound; it does
not add pixels or ordinary-play evidence.
Normal/ready/crouch control, status, stealth and item initiation add another
7,793 cases and 195 carried state-dispatch ticks against retail/rebuilt/independent
C. Command recognition, RNG, velocity, recovery, consumption and action wrappers
execute normally; terrain/ledge, motion selection/timing, root poses,
attack/jump/carry requests and presentation remain supplied boundaries.
Swimming, transitions, item actions, death and six disabled helpers add 3,107
cases and 320 carried actor-dispatch ticks. Two death sequences also execute
128 real item-dispatch ticks, eight actual pool allocations/drops, landing and
472 supplied draws. Trial's rear-bank/escape quirks, kind 0x11 falling damage and
death drop behavior are retained; terrain, poses, motion selection/timing,
equipment and presentation remain supplied. Ordinary-play coverage is unchanged.
The 1,204-byte water-transition controller and eight-byte disabled healing
effect now match. Trial's kind-10..1f drowning rule retains splash/action/health
write order and the same-frame death handoff. Another 883 scalar/callback/no-op
cases and 256 carried actor ticks execute water, swimming, recovery, breath-item
and death paths. Four death sequences execute 192 item ticks, sixteen actual
drops through landing and 620 supplied draws. Terrain, poses, animation
selection/timing, equipment and presentation remain supplied; no ordinary-play
coverage is added.
All twelve trial actor-state handlers now have readable source. Attack entry and
attack playback remain two complete nonmatching drafts / 6,888 retail text bytes,
sharing the corresponding main candidates. Entry retains eight register
differences, and attack its frame/allocation mismatch. Hurt now matches its full
2,408-byte trial body and 152-byte table, along with main's 2,412 bytes and table.
A conditional downed-delay expression and signed loop comparison preserve the
original shift order under the ordinary compiler profile.
Another 5,308 owned cases execute their full returns with retail/rebuilt/independent
C. A carried hurt/death sequence adds 64 actor and 64 item-dispatch ticks, four
actual drops through landing and 256 supplied draws. These remain CPU/source
checks with supplied motion/poses, equipment, projectile/effect and presentation
boundaries. Those drafts add no exact-C coverage.
Trial damage resolution (6,496 bytes), ledge entry (1,648) and the original null
resurrection entry (eight) now match, with another 120-byte hit table. Shared main
damage stays exact. Another 5,348 cases verify trial combat scaling, guards,
revival/status/death and ledge material/probe/effect rules. A lethal hit carries
through 64 actor and 64 item ticks, four actual drops and 256 supplied draws;
eighteen carried ledge/trap checks execute real activation before eligibility.
Terrain samples, poses, motion selection/timing and presentation remain supplied.
Data-only, handwritten and ordinary-play coverage are unchanged.
Trial activation now matches all 2,340 bytes through shared main/trial source,
preserving corpse-driven quotas, kind-0x10 exemptions, 6,000-unit retirement and
small-population resume rules. Another 1,512 cases cover policy, boundaries and
nine actual collision-body lifecycle steps. Trial physics is a complete shared
4,504-byte draft with 44 instruction differences, including the same frame
mismatch as main. Another 1,161 cases cover terrain recovery, water/hazards,
low player probes and ordered contacts. Three carried sequences execute 161
physics calls with actual terrain queries, plus 64 actor and 64 item ticks,
four real drops and 256 supplied draws. Contact generation, poses, motion
selection/timing, equipment and presentation remain supplied. No ordinary-play
coverage is added.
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
initializer draft differs only in fourteen stack-frame instructions: retail
reserves an additional unused 256 bytes. It remains outside exact coverage.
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

The trial color effect now matches all 264 bytes through the shared indexed-loop
source, preserving its blue wrap and zero-to-255 rule versus the main cap of 247.
Both images pass 24 carried mode changes over all 256 blue values with independent
C and complete table/backup guards. Color-table initialization remains a complete
292-byte draft against 308 retail bytes. Another 1,103 cases check the trial update
and module handoff. All three trial overlays load at 800cc2c8, with input dispatch
in the data module at 800cc76c. The trial data module now adds 43 exact C functions /
21,608 text bytes in 38 units, plus six read-only initializer bytes. These cover
AI assignment, controller/alert/steering helpers, idle and ranged/dog behavior,
combat dispatch, blade/unarmed/heavy controllers, pursuit, surroundings sampling,
trial escort/patrol, route input, waiting and the empty confusion/reserved entries.
All fifty current boundaries are reviewed: 43 exact C and seven complete drafts;
four semantic names remain unresolved. Input passes 930 owned cases but remains
16 bytes short in its radar branch; player initialization has eleven stack-offset
differences. The AI checker passes 2,406 cases, including 412 escort/patrol cases;
another 1,439 cover route/waiting/initialization and carried route state. The
combat checker passes 4,661 controller/chooser/carried-dispatch cases. The new
perception checker passes 1,404 cases across sight, corpse discovery/reaction,
chase, victory and empty entries. Those five complete drafts remain outside
matching coverage. The map-building module now has seventeen exact C functions /
8,572 text bytes in seventeen units, covering packing, actor-kind/free-placement lookup, terrain
variants, cursor coordinates, axis rotations, packed patrol traversal, validation,
camera updates/controls, cursor movement, input remapping, tool dispatch and
complete terrain/patrol editing.
The 1,124-byte terrain-step predicate remains a complete nonmatching draft;
actor editing and placement-kind lookup add complete 1,932/64-byte drafts against
1,956/72 retail bytes. The complete terrain-placement predicate adds a 1,112-byte
draft against 1,120 retail bytes. Its 42-entry inventory is provisional, with
twenty-one reviewed bodies; the main editor loop and resource/rendering paths remain raw.
The trial menu-layout module
still has no recovered C. The new editor checker passes eight full-map cases,
4,683 actor-kind, 1,568 terrain, 96 cursor, 384 rotation and 416 patrol cases,
plus 48 carried edit/pack calls, including independently linked C and real SDK
sine/cosine. Navigation adds 7,737 step cases, 96 validation passes / 34,195 actual
predicate calls, 640 remapping cases and 80 camera updates with SDK view
publication supplied. Camera/cursor controls add 407/2,736 cases, four live-callback
mutations and 385 carried calls / 313 clamp, sound and view events. Actual clamp,
rotations and trigonometry execute; sound and final SDK view publication remain
supplied. These are instruction/state checks, not ordinary-play evidence.
Actor editing and tool dispatch add 3,600 cases plus 64 carried calls / 228
events, including unique-kind relocation, mission-dependent deletion, rotation,
palette repeat, patrol entry and live mode/input changes. Those actor-only checks
supply terrain/patrol editing, sound and SDK view publication; the other helpers execute.
Terrain placement adds 5,845 cases without supplied callees and 64 carried calls
through the actual paint caller. With only sound supplied, 37 accepted edits,
27 rejections and 164 ordered events agree using the independent predicate and
variant application. The complete terrain controller now matches all 2,444 bytes.
Another 3,732 state cases, sixteen signed/narrowed palette cases, five live sound
mutations and 136 carried edit/pack calls / 218 events execute actual placement,
variant cycling/application and packing with only sound supplied. Rendered maps
and ordinary editor play remain unverified. The complete patrol controller now
matches all 1,652 bytes. It passes 3,880 command/edge/capacity cases, 29 callback/
narrowed-return cases and 347 carried dispatcher calls / 1,392 events. Actual actor
entry, terrain-step validation, route traversal and camera/cursor helpers execute;
sound and final SDK view publication remain supplied. Five saved edited routes
pass actual allocation, decoding, 2,560 AI ticks and cleanup with waypoint-arrival
positions/yaw supplied. These are CPU/source fixtures, not ordinary-play or
navigation-physics evidence. The module has seventeen exact C bodies and four drafts.
Total exact C is 959 function bodies / 509,372 text bytes in 721 units, counting
shared functions separately in each compiled image.
47 separate data units now own 45,951 initialized bytes: twenty-one main
units / 19,298 bytes across actor, terrain, stealth, AI and item tables, including
64 named handler references, plus the 153-record weapon table, its 98 model-name
strings, six loot destination indices and the mission-map marker/color/scale/layer/
reveal-input data, mission item unlock placements/selections and campaign
sequence/start tables, three actor command tables, four button mappings and
all 33 spline basis rows, standard/stealth camera poses, mode selectors and origins,
24 map-render and 24 animation rows, nine story overrides and eight visibility windows,
plus both mutable model color banks and their lazy-initialization sentinel,
nineteen music cues, 35 introduction/training cues, terminators and 24 ambient
intervals, plus fifteen named effect handlers and both particle-burst tables.
Four trial data units own its color initializer, music catalog, effect handlers
and burst tables, totaling 2,748 bytes. Twenty-two game data-module units /
23,905 bytes own actor, motion, cast, stealth, weapon-timing and loot definitions.
These are counted separately from text units/functions.
Each image's relocated effect/burst data passes 192 weighted, 120 directed and
twenty routing cases. All fifteen routes have supplied handlers in the isolated
dispatch check. A separate 32-frame sequence executes actual pool/constructors,
burst initialization, point/rectangle updates, transforms and natural removal/
reuse: four constructions, 36 updates and 272 supplied tiles per image. Original
data reads are rejected, including its physical RAM alias. Projection, matrix
composition, final tiles and the campaign map-effect callback remain supplied;
this is CPU/source evidence, not ordinary play or rendered pixels.
Relocated audio tables pass 510 selections / 2,160 carried calls / 912 XA updates,
880 ambient edge cases, 7,680 retained ticks / 109 supplied key-ons and seven full
introduction sequences / 4,064 supplied frames. Original table reads are rejected.
XA logic, CD-position arithmetic, RNG and sound arbitration execute; CD/SPU
replies and introduction resource/input/presentation boundaries remain supplied.
This adds no audible playback or ordinary-play evidence.
Both images' relocated color banks pass 53 existing model/color cases, plus
seventeen carried lifecycle calls through 105 actual bank-selection/face-packet
draws per image. Original table reads are rejected. Actual allocation, coordinates,
RGB packing and color effects execute; camera matrices, projected vertices and
bounded face COP2 operations remain supplied. The color loader draft, rendered
pixels and ordinary-play evidence remain separate unresolved boundaries.
The map-engine data and actual consumers pass 2,226 authored-data cases and 1,664
carried texture/palette updates. Independently linked C rejects reads from the
original table span and preserves all relocated data/guards. File acquisition,
loader allocation/animation setup, final drawing/projection and device boundaries
are supplied; animation setup separately executes the actual effect pool. These
are CPU/source checks, not ordinary-play or rendered-map evidence.
Camera data and actual consumers pass 976 endpoint cases, 1,024 dispatch cases,
288 carried updates and 568 stealth searches with the retail table locations
poisoned in independent-source runs. All 44 standard poses, 37 selectors,
28 stealth poses and 21 origins are owned. Real SDK matrix/trig code executes;
terrain, model-root, clip, placement and view/color boundaries are supplied.
The existing strict whole-camera draft stack-pad mismatch remains unresolved.
Spline coefficients agree with independent cubic formulas. Relocated table and
motion C pass 796 carried fraction seeks and all 1,191 JP clips / 13,213 recorded
pose states, alongside 152 evaluator, 110 tangent/seek and 176 playback cases.
The bounded COP2 and publication hooks do not establish rendered animation/play.
The input tables pass 808 mapping/analog and 155 recognition/injection cases,
200 carried sequences / 4,000 input ticks, and twenty actual ready-controller
checks with independently linked C data and consumers. SDK transport and the
ready status gate are supplied; full state/guards and returning ABI are checked.
The campaign tables own all 259 records and 33 signed starts. Relocated data
passes 6,216 transition cases, 232 complete routing checks / 9,832 carried phases
and 112 objective checks covering all 56 gameplay records. Real routing and
mission-objective code execute with the documented phase/resource/actor/display
boundaries supplied. These checks do not establish ordinary campaign play.
All thirteen images remain byte-exact. Death control at `8002c394..8002d354` and its corpse blood-pool
wrapper now match and pass the existing JP instruction records. The nearby
water-effect dispatcher and terrain/collision initialization loader also match.
The effect-pool lifecycle now matches and passes ownership/exhaustion checks.
Point/ripple construction, four-burst water spray, sprite construction and the
composite water splash now match as well. Point/rectangle particle updates and
effect transform setup also match and pass the existing saved JP particle states.
Weighted point/rectangle bursts and directed spread now match as well.
Sprite dispatch/linear updates and ember, smoke, dust, healing, dispersing and
sleep-gas callbacks now match, with saved JP sprite-state/submission replay across
all seven known motion modes. Hit-spark, stationary-flame and burning-actor
construction now match, including the fourteen-bone selection table. All five
smoke/dust/puff variants, dispersing smoke and sleep-gas construction also match.
Movement dust/water/bubble trails and complete healing effect construction now
match as well, including the six-bone initializer and rectangle particles.
Complete explosion construction, weighted fuse sparks, confusion powder and the
eight-particle actor flame fan now match too. Complete sloped ripple updates and
quad geometry now match and pass the existing JP surface-state/drawing records.
Blood-pool allocation, terrain placement, growth and fading also match.
Blood-drop allocation/dispatch and all five motion/drawing modes now match,
including terrain transitions and saved JP surface-state/drawing replay.
Both impact-particle variants, directional blood particles and the hit-blood
wrapper also match. The complete blood emitter now matches as well: reusing the
first loop counter for the final drop-count bound resolves its register allocation.
Rain/snow initialization, density controls, block respawning, thunder timing and
both complete drawing/update callbacks now match.
Seven primitive/texture-page submission helpers now match and pass packet,
ordering-table and work-buffer checks.
The five complete screen-blend functions now match, including cached fade
patterns, packed-color overlays, mask preparation and framebuffer blending.
Map effect initialization/update/clearing and the main effect dispatcher now match,
along with texture-effect construction/removal and complete animation/scroll
callbacks. Quad construction/drawing, both wind emitters, wind motion and ambient
ripple/impact spawning also match. Complete paper construction and all four motion
callbacks now match too, with construction, RNG and update record replay. Next:
the remaining effect paths and game/engine recovery. Texture template setup and
the complete effect resource initializer now match as well. Line-trail, projected-quad
and actor-shadow allocation/update/drawing also match. Fragment drawing/lifetime and
story/overlay sprite helpers now match; fragment construction remains a complete
behavior-checked draft. Map-model initialization/rebasing, storage reset, page
release and paired texture/palette animation initialization also match. The complete
map cache allocator/compactor now matches and passes owned allocation, overlapping
move, exhaustion and failure/retry checks. Map texture/archive selection also
matches and passes owned upload/cleanup checks. Continue the mission streaming paths. The adjacent
terrain height, probe, ray and traversal bodies now all match exactly.
Collision registration and iteration also match, completing the adjacent
registration/generation/iteration/nearby-query block.
The complete hurt controller now matches both main and trial images. Attack has
a behavior-checked nonmatching draft; its code generation and the older
AI/terrain drafts stay on the matching work list.
Camera initialization now matches and passes 112 owned cases. All 5,520 saved
camera records still pass with the exact build. The complete camera dispatcher
has a nonmatching draft: saved camera fields agree throughout the same replay,
but 148 records differ in an untouched ray-vector word copied to collision scratch.
Its sixteen-byte frame difference and seven mirror-path register choices remain
open. In-game HUD initialization, drawing, numeric sprites and enemy-health
registration now match, and all 4,260 saved HUD updates pass. Item-strip and
pickup-notification drawing (`800515b0`/`80051c4c`) also match and pass the same
records with independently linked C. The campaign dispatcher `80062310` and
event-module wrapper `8006340c` now match, including all 483 existing route cases.
Complete mission preparation `800646bc` now has a behavior-checked draft; five
epilogue scheduling instructions remain different. The complete mission loop
`80064a34` now matches and passes the saved objective/countdown, population and
carry-exit records. Ambient sound, the actor update/draw traversal and complete
actor activation now match and pass their saved records. Frame presentation and
buffer switching and graphics initialization also match; continue mission actor
loading and remaining mission/engine bodies. Six images have no C recovery yet.
The complete AI dispatcher and navigation helpers now match. The complete attack
starter has a verified nonmatching draft; its remaining event-table register
allocation difference is recorded at the end of this plan. Historical recovery notes follow.

Geometry recovery committed as `16304cb` (Codex):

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
claim full GTE or ordinary-play validation. The tool regression suite now contains eleven checks.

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

The historical release/query increment (`3fe5019`) recovered `vfree` (`800143e8`, 192 bytes) and
`vsize` (`800144a8`, 104 bytes) as a single readable C unit. T2 places the next
pointer before the size/used word (the reverse of T1). Freeing walks the list,
coalesces previous then next, ignores unknown/interior/repeated pointers, returns
null, and leaves `LastAllocation` unchanged. `vsize(NULL)` returns the largest
free span only after initialization. These are T2 behaviors, not T1 assumptions.
Original/rebuilt checks cover four coalescing/query scenarios and eleven calls
through the then-unrecovered allocator before freeing through C. All five allocator
routines are now recovered, as recorded below.

Allocator recovery is now complete for `800140bc..800146a8` (five functions,
1,516 bytes in `src/game.exe/memory.c`). `valloc` (284), `vrealloc` (528) and
`vmemoryGC` (408) match under the unchanged default compiler profile. Two-step
header/request subtraction preserves the original expression boundaries; a named
next-block capacity preserves resize's sum order. No dummy code, volatile barriers
or exceptional flags are needed. Initial-header memcpy retains the original
unaligned block-copy form. T2 rounds before resize's zero test, allocates even for
`vrealloc(NULL, 0)`, and may slide an allocation into a smaller adjacent gap using
forward memcpy. Preserve those cases.

Memory checks now cover release/query edges, eleven allocation sizes, both split
threshold sides, null/zero resize, seven resize and seven compaction scenarios,
including payload preservation under overlapping moves. All pass against original
and rebuilt instructions. `tools/match.py` isolates a source span with the same
four-byte subalignment as the full build and saves listings locally.

Allocator completion committed as `95f6044` (Codex).

System/file recovery now adds ten functions:

- Cleanup registration (`800146a8`) preserves insertion order, duplicate
  suppression and reseeding only on insertion. Its counter is signed 16-bit.
- `SystemOut` is the 36-byte non-returning wrapper at `80014acc`, separate from
  the debug menu beginning `80014af0`. The prior Ghidra function table has this
  boundary; its C export and spim's span merge the wrapper/menu.
- File initialization, packed/disc fallback, existence retry, packed-file hash
  lookup, fixed-buffer module loading, blocking begin/poll and read setup match.
  Read setup copies the name even when busy and reserves `size / 2048 + 1`
  sectors, including one extra for exact sector multiples. A poll can change the
  full sector count before the return truncates it to signed 16-bit.
- The pack lookup temporarily terminates the directory substring, restores the
  separator, hashes directory/name separately and calculates size from the next
  pointer or pack extent. Leading/forward slashes are not silently normalized.
- Hashing retains SDK toupper behavior for high bytes. The importer's ASCII-only
  hash is suitable for disc paths, not a replacement runtime character conversion.

`tools/check_files.py` passes 333 hashes, pack lookup/path restoration, eight
read-setup cases (disc calls stubbed) and cleanup/RNG checks on original and C.
Tool regression checks now total eleven. No ordinary-play validation is claimed.

The game module load address is now verified as `800d0610` for movie/event/datamng
through the matching loader and all three caller strings; configuration records
it. Overlay GP/BSS and the other five module load addresses still need review.

The broader T1 instruction-shape search covers SDK candidates too: 21 source
functions have candidates, with 12 one-to-one proposals. No new game functions
were identified by exact shape beyond the first two geometry matches. Reports
now retain ambiguity on both sides; tiny unrelated wrappers and aliases must not
inflate identities or coverage. A future near-match search needs instruction/
call-graph similarity, not indiscriminate immediate masking.

Next: resolve the disc/volume lookup (`800155c0`) compiler-layout differences,
review executable launch and saved-state initialization, then controller/actor/
animation and the fuller function inventory. `LoadFilePack` (`8001515c`, 240 bytes)
has a readable draft in ignored `scratch/file_pack_load-draft.c`; its original
112-byte frame includes 80 bytes with no observed accesses. Do not add a dummy
array just to force that frame. Its matching lookup is already recovered in
`file_pack.c`; loading the pack itself remains original bytes. Debug menu,
launch screen and the launch routine are also still unrecovered.

The file state-machine increment recovers `PollFileRead` (`80015394`, 372 bytes).
Its named phases are idle (-1), seek (0), wait-seek (1), and data (2). Seek/read
errors restart at phase 0; completion pauses the drive and either retains a fixed
buffer or shrinks and compacts an owned allocation. The command location buffer
is 16 bytes, inferred from its stack extent and the following mode word.

Two earlier type/name assumptions are corrected: `DiscFile` is a 16-byte volume
record, separate from the preceding 24-byte SDK CdlFILE; `8008e4a4` is remaining
sectors, so its name is now `FileReadRemainingSectors`. Thirteen poll/completion
fixtures pass with stubbed CD transport and real position conversion/allocator.
The full file suite still passes all prior hash, pack, read-setup and RNG cases.

Disc lookup review shows an eight-slot LRU cache at `8008f490` (2048 bytes per
slot), cached sectors at `80093490`, LRU shorts at `800934b0`, VOLUME.DAT's SDK
file record at `800934c0`, and directory-index entries beginning `8008ec90`.
The next function scans sorted 16-byte volume records with 128 entries per sector.
Its complete 1380-byte span and prior JP export are available locally; no C
replacement of that lookup or its transport has yet been counted.

The same increment also recovers pointer-bundle relocation and release at
`80015b24..80015bbc` (104 + 48 bytes), corroborated by image and effect callers.
The count's high bit prevents a second relocation and gates release; relocation
keeps its signed short loop index and unsigned pointer arithmetic. Empty bundles
are marked, and freeing a bundle inside another allocation relies on vfree's
existing unknown-pointer behavior. Focused fixtures preserve those distinctions.

Disc lookup now has a reviewed draft in `nonmatching/game.exe/file_disc.c`.
It preserves lazy header/directory loading, eight-sector LRU replacement, retry
loops, page-last-key skipping, sorted record early exits, pathname restoration
and conversion of volume-relative sectors to absolute sectors. Directory entries
are 8 bytes; volume records are 16 bytes, 128 per sector. The mode word is reused
as the signed file/directory loop index, with an unsigned shift for page selection.

`tools/check_volume.py` compiles this draft at a spare fixture RAM address using
the normal pinned compiler profile. Thirty synthetic lookups (including lowercase
paths, cache hits/eviction, missing files/directories, page boundaries, failed
search/seek/read retry and drive-not-ready) match original results, cache contents
and CD calls. Forty paths from GAME.EXE/module metadata also resolve against the
user's Japanese VOLUME.DAT with matching records and cache/transport traces.
Only CD transport is stubbed; hashing and SDK position conversions run normally.
These fixtures are not ordinary-play evidence.

The draft emits 1,384 bytes against retail's 1,380. Its frame is 56 bytes against
retail's 64: key words stay at sp+16/+20, but the mode/index moves from sp+32 to
sp+24. Header-load scheduling also differs; the page-skip subtraction matches
when its next-page calculation is kept as two assignments.
The unused eight-byte stack extent remains unexplained; do not add dummy locals,
padding or exceptional flags to manufacture a match. Matching coverage at that increment remained
22 functions / 4,180 bytes. The draft is versioned separately so the recovered
algorithm and verification survive while this boundary remains open.

The controller helper increment (`1be9c6c`) added nine exact functions (1,648 bytes) in five units:
initialization/shutdown, reset, input extraction, history update, command lookup/
injection, vibration request and actuator-alignment reset. T1 PADCMD.C supplied
names/algorithm context; T2's records and logic differ substantially.

T2 stores four 38-byte port records, each with a signed state, a 34-byte report
and two motor bytes. The first two are decoded ports; the other two receive SDK
reports. Reset clears all four, then waits serially for port states 0, 2 or 6,
running VSync/ReadPadPorts each iteration. Initialization registers the shutdown
callback and retries mode requests; shutdown persists the current mode only in
state 6. `8007cf70` reads and clears an SDK update flag; its descriptive name
`PadConsumeUpdateFlag` records that side effect, not a persistent active status.

Input extraction accepts ports 0/1, copies four axis bytes, treats digital -1 as
zero and ORs direction bits from the sign/magnitude axes into the port's own button
word. Its return is signed 16-bit. History stores seven nonzero transitions;
unchanged or released input increments a signed short age and clears history only
at exactly eight. Command patterns contain an ID and seven shorts, terminated by
zero within a row and ID -1 between rows. A match clears only history[0]; command
injection replays each nonzero pattern backwards with an intervening release.
Vibration preserves raw motor bytes/durations and returns the previous duration.

The instruction suite passes 517 analog/input cases, eight history edges including
signed wrap, command matching/injection/empty-pattern cases, 31 vibration cases
and seven lifecycle scenarios. SDK transport is stubbed for lifecycle fixtures;
that increment still used original bytes for the low-level packet decoder.

`ReadPadPorts` is now exact too (`80015d38`, 1,160 bytes), including its seven-word
C-generated jump table at `80012088`. The build accepts an explicit `rodata` span
per source unit, validates overlap/bounds across all text and data spans, places
both at their original addresses and verifies both sizes/bytes. Data coverage
is reported separately. Three new ownership checks bring the tool suite to 14.
The isolated matcher also accepts a rodata address/size and always refreshes its
instruction listings, including successful matches.

The decoder copies all 34 report bytes, decrements only positive vibration timers,
and distinguishes disconnected/find-pad/find-CTP1/request-info/execute/stable states.
States 4/5 process input without replacing the previous stored state. Other unknown
states retain the copied report while clearing actuator alignment. Stable processing
consumes the SDK update flag; with both ports aligned and one update pending, the
first port consumes it and the second requests alignment again. Preserve that order.

The 0x73 report's four axes use sign/magnitude encoding: raw 128 maps to 0, raw 127
to 128 (negative zero), raw 0 to 255, raw 255 to 127. Find-CTP1 and other report IDs
clear axes. Button remapping tests any matching physical bit, combines logical bits
and maps the all-bits-set result to zero. Signed short map fields and an unsigned
short temporary reproduce the original arithmetic/register choices without special
flags. An additional 342 direct-state decoder fixtures cover all 256 axis bytes,
connection-state branches, timer expiry, remapping and successful/failed alignment.
Lifecycle checks now run the recovered decoder too.

Next: executable launch and saved-state initialization, then fuller function
inventory/T1 near-match comparisons and actor/animation/mission logic. Volume lookup
and LoadFilePack compiler-layout differences remain open; do not count them as C.

Executable launch is exact at `80014870` (288 bytes). It displays the loading
screen, disables VSync callbacks, waits ten frames, walks cleanup callbacks in
insertion order, flushes/reinitializes CD, installs the requested VSync callback,
retries the speed-mode command and executable read, stops callbacks, waits ten
frames and invokes Exec with initial stack address `801ffff0` and stack size zero.
The signed short cleanup count is reloaded during traversal: a callback can extend
or shorten that traversal. The two modified EXEC fields are at offsets 32/36;
the later saved runtime SP/FP/GP fields are distinct.

`tools/check_system.py` passes seven launch scenarios, including signed negative
counts, count changes during cleanup and repeated mode/read failures. Loading
screen, cleanup callbacks and SDK transport are stubbed. This verifies the launch
sequence and header mutation, not an actual executable handoff or ordinary play.

Saved-state initialization at `80014990` is a reviewed nonmatching draft. The
2,088-byte region at `80010000` contains settings, three 30-byte stock arrays,
three arrays of eleven 8-byte mission records, 32 groups of three 16-byte slots,
and further partly unidentified fields. The draft zeroes the entire region,
sets the signature/default options and 180-second idle timeout, marks the first
mission record for each hero with time 59999, initializes the 96 slot leading
words to -1, clears the 32 bytes at offset `79c`, and assigns the stock defaults.
The PC progress implementation and menu/game consumers corroborate the named
record/stock fields. The byte at offset 9 is a difficulty option: game setup
converts it to `3 - option`. The unknown slot contents and byte flags stay unnamed.

Four complete-buffer fixtures (zero, all-one, seeded dirty and initialized input)
pass against retail, including untouched surrounding bytes and real SDK memset
call extents/order. The draft emits 312 bytes against retail's 316 with the same
48-byte frame. Its flag loop recomputes base + index instead of decrementing a
pointer; two constant loads are also reordered. Do not count this draft as matching
C. Standalone draft linking is shared with the volume fixture; its 30 synthetic
and 40 Japanese-disc path checks still pass.

Next: recover the loading screen and its image/sprite types, then extend the
GAME.EXE function inventory and T1 near-match comparisons into actor/animation/
mission logic. Volume lookup, LoadFilePack and the save initializer still have
explicit unresolved matching boundaries.

Launch/save review was committed as `d4ccf5e` (Codex). The next increment recovers
six exact loading/image functions (1,216 bytes): the loading screen `8001473c`,
TIM upload `80017600`, bundle upload `8001779c`, sprite creation `80017848`,
sprite drawing `80017944` and sprite release `8001796c`.

The loading screen clears VRAM with the display disabled, loads the TIM named
by `8001200c`, creates a sprite, frees the file allocation and draws nine slices
at x = -80..80 in steps of twenty, y = 88. Each slice uses image height / 9 and
advances its byte texture v coordinate by that truncated height. It presents,
swaps the display buffer, frees the sprite and enables display. T2's sequence
differs from the T1 loading splash.

TIM upload parses through the real SDK GsIMAGE ABI, uploads pixels first, then
handles an optional CLUT. It examines sixteen or 256 entries according to mode.
Any colored entry with bit 15 already set preserves the entire authored palette;
otherwise each nonzero entry in that first bank gets bit 15. Zero stays transparent
and `8000` does not trigger mixed-palette preservation. Additional palette banks
are uploaded unchanged. The loader masks its shared descriptor's mode to two bits
and waits for DrawSync only when the signed defer flag is zero.

Image-bundle loading relocates the pointer table, defers individual waits, uploads
each image, clears the defer flag, frees the bundle and waits once. Sprite creation
allocates the SDK's 36-byte structure, derives dimensions/page/UV/palette coordinates,
sets centered pivots, unit scale and neutral RGB, and preserves the padding byte.
T1 provides the verified SDK layouts and algorithm context; all six T2 functions
rebuild with the ordinary compiler profile, including the short palette count/index.

`tools/check_graphics.py` passes 48 TIM/palette cases, fifteen sprite cases, six
relocated/unrelocated bundle cases and two complete loading sequences. TIM parsing,
texture-page calculation and allocation/free execute normally. GPU calls, frame
presentation and the loading-screen file read are stubbed. These checks establish
state and call ordering, not rendered output, frame timing or ordinary play.

Next: build a fuller GAME.EXE function inventory and compare instruction sequences
with T1 even when registers, layouts and small blocks differ. Use the results to
prioritize actor/animation/mission recovery; the three recorded nonmatching utility
boundaries remain open.

Image/loading recovery committed as `3037aaf` (Codex). Inventory tooling now
reconciles the fresh spim candidates with both the older PC `jp-game/functions.tsv`
and the more complete `jp-current-functions.tsv` (449 game entries, versus 373
in the older export). The combined report has 520 provisional game entries,
including the reviewed split between SystemOut and DebugMenu, and 941 SDK-region
entries. Those SDK entries include short internal labels; neither count is an
audited function denominator.

The provisional game windows cover the entire candidate game text without gaps
or cross-window branches. Two extent conflicts remain visible: spim merges
SystemOut/DebugMenu, and the old Ghidra export truncates `80018e6c` by 56 bytes
relative to spim/current analysis. There are 110 gaps in the SDK-region metadata,
286 conflicting SDK extents and 234 data-pointer targets without entries (including
internal dispatch labels). Ten direct-call targets lack an entry, all outside
GAME.EXE text; eight match the previously recorded game-module entry points and
two are called from SDK-region code. Indirect-call/data ownership still needs audit.

`tools/t1_similar.py` adapts T1's mnemonic four-gram search, then compares full
sequences for a bounded shortlist. It compares 469 T2 windows of at least 64 bytes
against 590 exact T1 C functions by default. Candidates retain alternative names,
boundary status, source object, sequence/four-gram scores and named-call differences.
T1 call-relocation names disambiguate SDK aliases; a repeated single free call is
not several distinct supporting callees. No name or code is adopted automatically.

The search independently recovers the movement/direction/motion relationships
already documented in PC `docs/tenchu2-reuse.md`: `8002f2ac` / GetMoveSpeed,
`8002f4ac` / GetDirection and `8001acdc` / PlayMotion. These are useful next targets,
with explicit T2 parameter/arithmetic/update differences. Other high-scoring free
wrappers remain ambiguous. The strict relocation and instruction-shape tools still
produce their previous 5/2 and 21/12 candidate/one-to-one counts after sharing the
reference loader. Six tool checks bring the regression suite to twenty.

Next: recover those movement/direction/motion functions using the T1 C and prior
T2 behavior evidence, then their larger animation-manager and actor callers.


Movement and motion playback now add eight exact functions (2,552 bytes). Six
contiguous motion functions share `motion.c`; movement/direction have separate
spans. All compile with the unchanged default profile and no compiler-only code.

T2's model parts are inline 88-byte records, with an 80-byte SDK coordinate and
SVECTOR rotation. The motion manager is 28 bytes with a 32-bit mask, and each
spline control is 20 bytes with one key pointer and adjacent next key. These
layouts differ from T1. Only established model fields are named; the unrecovered
prefix remains opaque. Movement preserves vector y/padding, and direction adds
a half-turn before subtracting the full rotation, narrows for comparison and
folds only once.

PlayMotion advances its signed short count even when pose work is skipped;
negative loop values stop it. HoldMotion sets loop -2 without changing count,
then PlayMotion's completion can make that -1. Blending uses the current control
key and a signed short negated count: count -32768 therefore divides by -32768,
not +32768. The existing PC model widens that edge before negation; the decomp
preserves the original instructions. Root translation and bone zero share mask
bit zero. Active poses clear root x/z when bit 31 is unset; blending/held poses
do not. MIPS shifts also wrap bone indices modulo 32.

Spline tangents retain the signed-byte interval, signed-short slopes, 32-bit
products and interleaved component stores. Seeking can move both backward and
forward; a count beyond the control duration leaves output/control untouched.
The GTE evaluator at `8002f628` is still original assembly. Its MAC calculation
and separately shifted fourth Hermite term are preserved by the bounded fixture
hook reused from the existing PC pose oracle.

Geometry checks now cover 345 length, 304 cosine, 336 movement and 345 direction
cases. Motion checks cover 110 tangent/seek cases and 176 playback cases, including
complete model/manager/control buffers, guards, publication order, signed wrap,
held poses, masks and 33 bones. Matrix publication is stubbed, and the GTE hook
implements only the evaluator's operations; these checks do not validate rendering
or ordinary play. Existing private replay passes all 1,191 clips / 13,213 recorded pose states
against original and rebuilt code, including selection, skip/seek and partial
overlay events. Selection/overlay still execute original bytes in this increment.
The replay is available through `check_motion.py --private`; its data remains
outside Git.

Next: recover motion selection/overlay, registration and manager setup using the
now-verified types, then continue into actor/model and mission callers.


Movement/playback recovery committed as `e3424eb` (Codex). Motion setup now adds
five exact functions / 1,960 bytes in `motion_setup.c`, completing the contiguous
`8001a534..8001b5ac` group (eleven functions, 4,216 bytes).

Library loading formats a character/stage path, relocates a null-terminated
array of motion pointers and each root/bone track pointer relative to the library
base, then resolves the common registrations supplied by the game data module
at `800d2f68`. The prefix table at `8008e4fc` is read-only in reviewed references;
its const qualification preserves the original compiler scheduling. Registration
uses signed-short indices, stops at any negative action and selects the first
matching motion id. On a missing id it still reads the null entry's id before
storing null, as the original does; no host-style null guard is substituted.

Manager setup always resets the mask. A supplied registry is resolved in place;
a null registry requests release only when the terminator's motion field marks
ownership, then clears that marker through the retained pointer. A supplied
model allocates (model part count + 1) controls without releasing prior controls;
a null model releases controls without clearing the manager pointer. Fixtures
retain these lifetime/dangling-field behaviors and execute the real allocator.

Selection checks the local registry before the optional common registry. Failure
returns -1 without changing state. Action -1 restarts the current motion; selecting
the current action also restarts. It returns the clip id, negates blend into a
short, clamps bone count to the model, initializes controls and normalizes only
the selected bone rotations. The original signed remainder and narrowing are
preserved; mask bit 31 is enabled.

Partial overlay saves the manager and 21 controls on the stack, selects the new
clip, then restores only the previous action/count/loop/clip fields. New part count,
mask and rotation normalization remain. Controls outside the requested mask are
restored only through the penultimate selected bone, leaving the last bone
replaced regardless of its bit. Different track durations remain per-control.
The stack capacity is retail's 20 model bones plus root, not a new safety limit.

`check_motion_setup.py` passes 152 selection/overlay cases, four registration
cases, eight allocator/lifecycle combinations and six synthetic library loads.
It checks full state/control/model buffers, guards, unchanged failure paths,
local/common precedence, held clips, negative counts and actual heap layout.
Only file acquisition is stubbed for library tests; real SDK sprintf and all
relocation/registration code run. Existing pose replay is repeated after replacing
selection/overlay with C. No ordinary-play or overlay-module initialization proof
is implied by these isolated cases.

Next: recover model-coordinate publication and model/actor setup, then continue
into the larger gameplay callers. The library's data-module table still needs
ownership recovery alongside that module.


Motion setup committed as `0ebf6ef` (Codex). Model recovery now adds six exact
functions / 1,028 bytes: two-bank color effect, coordinate initialization, both
rotation publication conventions, model creation and instance release.

The model prefix is now identified: a header pointer followed by one 88-byte root
coordinate/rotation record, then inline bone records. `root.rotation.pad` is the
motion-height scale formerly exposed as `root_height`; motion code still rebuilds
exactly after the type refinement. The MDL header contains signature, relocation
state, bone/vertex/face counts, face pointer and 16-byte bone headers with position,
parent, vertex count and vertex pointer. PC asset parsing corroborates this layout.

Creation relocates pointers only when the entire relocation short is zero, sets
bit 15, and initializes both grayscale color banks only in that branch when the
first word is 255. It retains signed-short allocation sizing. It clears the new
instance, initializes root and bones, supports forward parent references through
SDK child links, copies bone translations and stores bone zero's Y as root height.
Release frees only the instance, retaining the shared relocated header.

Coordinate initialization clears all 88 bytes only for a new allocation. Supplied
records retain rotation, working matrix, parameter and child fields except those
touched by the real SDK initializer. Matrix publication uses RotMatrixYXZ or the
reviewed T2 RotMatrixZYX callee and clears the coordinate dirty flag. Tests run both
SDK routines rather than stubbing publication for this group.

The color effect saves both 256-entry RGB banks, adds 32 to the first bank's blue
channel with saturation at 247, drops its high byte and copies that result into
both banks. It runs only when the integer mode changes. A transition between two
nonzero modes saves/applies again; disabling restores the latest backup. This is
preserved rather than simplified to a boolean toggle.

`SetModelColors` at `80017e38` has a separate readable nonmatching draft. It selects
one bank, fills grayscale or packs 768 input RGB bytes, then backs up both banks.
The draft emits 292 bytes versus retail's 308, with no frame versus an unexplained
32-byte retail frame and different loop scheduling. No dummy locals/padding or
exceptional flags are introduced. The original function remains in the exact build.

`check_models.py` passes 13 color transitions, eighteen coordinate cases and sixteen
creation/release cases against original/rebuilt code and the separately linked
color draft. It checks entire records, parent/child links, headers/guards, color
backups and allocator layout; memset and SDK coordinate/rotation code execute
normally. Motion setup and all 1,191 clips / 13,213 recorded pose states also pass
after the type refinement. These remain isolated state checks, not drawing or
ordinary-play validation.

Next: continue through model projection/drawing and actor construction, using the
verified MDL/coordinate layouts. Resolve the color loader's compiler boundary when
source context explains it; do not count its tested draft as matching C.


Model construction recovery committed as `5103526` (Codex). Projection and draw
dispatch add three exact functions / 944 bytes, plus a 28-byte switch table.
The default compiler profile remains unchanged. Array indexing of bone headers
reproduces the original loop induction; no manual scheduling or padding is used.

`ProjectModelPoint` obtains and publishes the coordinate matrix, projects the
global origin and shifts the SDK depth again by two. It rejects zero depth, depth
above the signed limit, or screen coordinates outside inclusive ±320/±240. An
optional output is written only after those gates. `DrawProjectedSprite` writes
XY through that helper, narrows both scales to short, then draws only when depth
is at least 300 or the narrowed signed scale exceeds 4096. Thus scale wrap and
the skipped 75..299 depth range remain; no continuous perspective-size substitute
is introduced. Priority is narrowed signed at this caller and forwarded unsigned
to the SDK by the existing sprite wrapper.

The draw dispatcher uses signed model vertex/face counts, refining their header
types. Fewer than 126 vertices selects scratchpad storage; other counts select
the 1,024-record buffer. Modes 0/1/6 normally check bone-zero visibility and an
unsigned packet budget using signed face-count division. Bit 15 bypasses both
gates. Each bone is then projected and color bank zero selected. Modes 2..5 use
bank one and only the first bone; the software mode sets ordering bias to -1
while drawing, then clears it rather than restoring the previous value. Exact
comparisons against whole modes 4/5 occur after the low-nibble switch, so flagged
versions take the clamped path. Unhandled low modes still draw faces with the
existing color bank. Failure still leaves the selected vertex-buffer pointer.

`check_model_draw.py` passes 38 projection, 21 sprite and 132 dispatch cases,
including boundary rejection, output guards, scale wrap, signed counts, both
drawing pages, unsigned budget wrap and full-mode comparisons. Matrix/projection
SDK calls and handwritten polygon routines are checked call boundaries. The
retail work-base accessor and sprite wrapper execute. These fixtures do not
validate GTE projection, generated polygon packets or rendered/ordinary play.

Next: review and recover the handwritten vertex/face pipeline and ordering-table
compaction separately from C coverage, then continue into actor construction.
The already-tested spline evaluator is another handwritten assembly boundary.


Projection/dispatch recovery committed as `e465938` (Codex). The build now accepts
explicit handwritten assembly units and reports their text/data/units separately
from C, including the verification JSON. Unknown kinds and C-only GP options on
assembly are rejected. Text/rodata ownership, sizes, overlap and full-image
identity remain equally enforced for both source forms.

Two reviewed assembly routines replace raw spans: `CompactOrderingTable` (108
bytes) and `EvaluateSpline` (204 bytes). The former uses a manually planned
register layout and `addiu t9,zero,0`, unlike the verified compiler's zero move;
its two callers are presentation paths. The latter is the T2 form of T1's
handwritten GTE Hermite helper, with adjacent keys and unsaturated MAC reads.
These are source-form decisions supported by instructions and callers, not
failed C attempts counted as decompiled code. Sources have named labels,
register/ABI contracts, algorithm comments and preserved delay slots.

Ordering compaction starts at entry 2047 and stops before processing entry zero.
It bypasses gaps only when a later positive-count packet is found, preserving
the final empty tail and packet payloads. The count-byte test is signed, so
128..255 are treated as empty. Twenty-two whole-chain fixtures cover empty lists,
multiple packets per depth, leading/interior/trailing gaps, signed counts,
entry-zero exclusion and both cached/uncached descriptor aliases. All tags,
payloads, guards, descriptor fields and saved registers are checked. No DMA or
GPU timing is simulated.

The spline evaluator constructs a GTE matrix from adjacent keys and the first
tangent, uses MVMVA for the first three basis coefficients, reads unsaturated
MAC1..3, and adds the fourth tangent product after a separate logical shift.
It preserves output pad and input state. The existing pose fixture now includes
152 direct evaluator cases spanning all 33 original basis rows, signed extremes,
MAC-versus-IR saturation and separate-term rounding. Existing tangent/playback
and private clip/state replay also exercise the newly assembled implementation.

Next: continue with the three handwritten vertex projection routines and face
packet pipeline, then actor construction. The rest of the renderer still uses
original spans; assembly recovery does not establish rendered output or play.


Ordering/spline recovery and separate assembly accounting committed as `3f9c162`
(Codex). The mode-five software vertex projector now adds 636 exact assembly
bytes. Its handwritten register plan, direct H read, explicit 64-bit product
extraction, zero-immediate form and trapping SUB are preserved. Two small
assembly macros name repeated product/row operations without altering scheduling.

Each matrix coefficient is shifted left ten before multiplication; each full
signed product is shifted right twelve separately before row sums and translation
wrap to 32 bits. Perspective multiplication keeps its low word and signed division
truncates toward zero. Nonpositive transformed Z writes zero XY and flags seven.
Positive Z retains the signed X range test, periodic low-halfword Y mask and
`Z - (ModelDepthLimit*16 - 4000)` test. The latter uses trapping SUB: replacing it
with wrapping arithmetic would erase the original overflow exception. Output
XYZ narrow to halfwords; there is no GTE saturation or clamp in this path.

The projector ignores input vertex pad/index values and writes from the start of
the selected output buffer. Its do/decrement/bgez loop processes count+1 records
for nonnegative counts, and one for negative counts except INT_MIN, whose decrement
wraps positive. This is retained rather than replaced with a normal count loop.

`check_model_vertices.py` passes 133 synthetic matrix/vertex cases plus the
depth-overflow exception case. It checks per-term rounding, 64-bit products,
perspective overflow, screen edges, Y wrap, cutoff equality, extra output, input
immutability, guards and saved registers. Only the raw CFC2 H read is supplied;
the fixture does not emulate GTE register-write semantics or rendering.

Next: recover the two remaining GTE batch projectors, preserving their three-
vertex batching/lookahead, then the face-packet builder. Those original spans
remain necessary and no complete renderer or ordinary-play result is claimed.


CPU projector recovery committed as `fb38b01` (Codex). Both GTE batch projectors
now add 1,384 exact assembly bytes (560 normal, 824 clamped). Their shared
annotated pipeline and flag macros express the repeated instructions once;
separate source units instantiate the normal and clamped entry points.

The first vertex's unsigned pad supplies the output starting index. Both routines
always store a triple, round positive counts up to triples, and load/project one
additional triple before storing the final results. Zero and ordinary negative
counts still store three vertices. Mode bit 2 selects a 0x8000 depth threshold;
bit 14 bypasses all flag generation and zero-depth clamping. Other bits are
ignored within these routines. Nonzero depths test shifted depth and the
[-160,160)/[-128,128) viewport, setting separate far/left/right/top/bottom bits.
Zero depth sets all flag bits; only the clamped variant first limits screen XY
to symmetric ±1023/±511. No normal path saturation or rounding is invented.

Ninety-four additional vertex fixtures pass both original/rebuilt routines. They
supply projected triples while executing/checking every COP2 load/read, all CPU
clipping instructions, output words, prefix/guards, saved state and exact final
lookahead inputs. Cases cover count boundaries, index 65535, signed depth-limit
wrap, all viewport edges, zero-depth extrema and mode bypasses. This boundary
fixture does not implement RTPT arithmetic or validate a rendered scene.

Next: recover the 5,832-byte face packet pipeline at `80018e6c`, including its
in-text dispatch table and triangle/quad variants, then actor construction.
The previous Ghidra extent is only 5,776 bytes, so include the trailing quad-chain
link instructions when assigning source ownership. Full renderer and ordinary-play
verification remain outstanding.


Batched projector recovery committed as `df72922` (Codex). The full handwritten
face renderer now replaces `80018e6c..8001a534`: 5,832 exact bytes, including its
56-byte in-text dispatch table. The final 56 bytes omitted by the old Ghidra extent
continue the quad subdivision chain; they are not a separate function. Named
handlers and shared packet/fog/subdivision macros preserve manual register use,
COP2 command words, instruction scheduling and delay slots.

`ModelFace` now records the verified 28-byte layout. Its vertex offsets are signed
byte offsets into projected records; any negative fourth offset denotes a triangle.
The renderer rejects a common clip flag or nonpositive signed NCLIP result before
dispatch. Only modes 0..6 have table entries; nonempty higher modes read beyond
the table, with no fallback. Existing dispatcher fixtures that stubbed faces do
not establish that these modes are safe through the full renderer.

Textured, faded, two-pass fog, opaque near geometry, fixed-depth quad and wireframe
paths retain their different depth arithmetic and packet ordering. Mode 2's page
bit 15 selects its opaque path. Fog-path colors beyond the final cursor are still
written in opaque mode 3. The triangle fog packet leaves an eight-byte gap before
its draw-mode command. Near triangles/quads split into four packets below depth
400; equality takes the unsplit path. Quad edge midpoints move one pixel away
from the center. New subdivision colors use original shade-index averages while
corner colors retain their depth fade. These distinctions are preserved.

`check_model_faces.py` passes 315 synthetic complete-buffer cases for original and
rebuilt instructions. It checks all seven modes, fog/subdivision boundaries, page
flags, common clipping, winding/area overflow, signed empty counts, packet fields,
retained padding/scratch writes, full ordering links, cursor and saved state. Its
bounded COP2 implementation supplies only NCLIP and AVSZ3, with SDK startup's
ZSF3=0x155. There is no rasterization, GPU/DMA timing or ordinary-play claim.

Next: actor construction and lifetime beginning at `8001b5ac`, reusing T1 HUMAN
context and the existing T2 analysis while verifying structure offsets/callers.
The presentation/control layer preceding model setup, much gameplay, SDK and all
other image sources remain unrecovered. Full renderer and ordinary-play evidence
are still outstanding.


Face renderer recovery committed as `6594415` (Codex). `CreateActor` at
`8001b5ac` (1,832 bytes) and `GetModelDimensions` at `8002f11c` (400 bytes) now
match as C with the unchanged compiler profile. PsyQ's comma-expression
`setVector` macro explains the original collision-field address calculations;
no extra locals, padding or compiler switches are used to force the match.

The constructor establishes the 360-byte actor, 24-byte character definition,
36-byte weapon row and 48-byte collision record layouts. Reviewed fields are
named; remaining thinking/terrain/actor fields retain explicit unknown spans.
Voice-bank assignment follows map/hero cast order (five plus index, default four),
corroborated by its voice callers. The signed input kind searches the definition
table before narrowing to the actor's byte kind. Definition/weapon searches have
no missing-entry guard, and actor registration has no capacity guard.

Initialization lowers spawn Y by ten, copies complete VECTORs including pad,
narrows yaw and sight range, and preserves character-specific collision shapes.
Kind 0x68 permanently sets its shared definition's health to 32767. Player-like
byte kinds set the activation limit to six and modify the shared dimension result.
Weapons load through shared definition caches, create independent model instances
and attach their roots to the specified actor parts. The -1 reset clears the
registry count, tracked actor and weapon cache pointers; it does not free actors
or cached models, and still reads the supplied position first.

Dimensions use accumulated parent-chain bone translations, not mesh vertices.
Each addition and subsequent absolute/negative value narrows to a signed short,
so -32768 remains negative after negation and can fail to increase an extent.
The result begins with `ProjectionOrigin` and retains its pad. Actor width
clamping compares the narrowed signed value; collision half-sizes divide toward
zero. Default/ready motion selection, thinking assignment, collision registration
and initial equip ordering remain intact.

`check_actor_setup.py` passes 94 bone-dimension, three cache-reset and 36 complete
actor cases against original/rebuilt instructions. Model, allocator, matrix,
motion, thinking and collision callees execute normally; only weapon file loading
and the terminal equip operation are supplied. Cases include parent chains,
short/position overflow, byte-kind truncation, signed registration-count wrap,
health-zero collision height, shared weapon caches and attachment parents. Full
actor bytes and shared heap/collision state are compared. This is not play evidence.

Next: actor loot/resource selection and lifetime/control, followed by the existing
T2 motion/AI/physics oracles. The constructor's collision/thinking callees still
execute original source-unrecovered spans; do not count them as recovered C yet.


Actor construction/dimensions committed as `aeb1218` (Codex). Four more exact C
functions add 868 bytes: `SetupActorInventory` (420), `UsesRelocatedActorTextures`
(92), `SetActorCollision` (292) and the `SetActorWeapon` context wrapper (64).
All use the normal compiler profile. The texture classifier is established by
both resource-loader callers, which relocate non-special kinds into six available
texture slots; it does not classify actor AI or player ownership.

Inventory setup clears 21 bytes, gives kind groups 0x20/0x30 a preliminary random
slot-15 amount, then scans a sentinel-terminated six-field definition table.
Zero fields consume no RNG or stores. High-bit amounts become their byte-negated
fixed counts; other fields use `rand() % (2*amount+1)`. The table's destination
indices can repeat or overwrite slot 15, and later writes win. The existing PC
loot oracle's 13,000 JP records pass for full inventory and final RNG seed against
original/rebuilt instructions, reading the verified disc module in place.

Body collision sizes reinterpret unsigned width/height as signed shorts before
division toward zero. Exactly zero health quarters the already-halved height;
negative health does not. Existing slots are reused, owner/flags are replaced,
and disabling delegates to the slot helper. The weapon wrapper restores the
previous global actor after forwarding a signed-short mode to the still-unrecovered
equip implementation.

`nonmatching/game.exe/model_part_collision.c` records the slot helper without
claiming a match. It emits 236 against 240 bytes; the only normalized instruction
difference is retail's `lhu v0; ... move s1,v0` versus the compiler's direct
`lhu s1`. Do not add a dummy move, special flags or a handwritten exception to
hide this compiler-generated residual. The helper checks capacity before even
reusing an existing index, zeroes a new 48-byte record, and increments the count.
Disabling marks bit 0x400 and clears the part's signed index without decrementing
the count or reclaiming the slot.

`check_actor_helpers.py` passes 80 synthetic loot/RNG cases, 265 signed texture
classifications, seven equip-context calls, nine collision lifecycle/capacity
steps and 45 body-collision calls. Collision cases also run the separately linked
draft. The existing complete actor setup suite still passes. File/equip/fatal-call
boundaries are explicit; none of these fixtures establishes ordinary play.

Next: recover `LoadActorResources` at `8001bed4` (descriptive working name), then
actor lookup/lifetime/control and the motion/AI/physics chain. Preserve the loader's
cache aliases and temporary-model lifetime quirks while reviewing its texture
relocation and two-pass resource order. The collision helper's four-byte residual
and other documented nonmatching boundaries remain open.


Actor helper recovery committed as `dd6199d` (Codex). The resource loader is now
readable in `nonmatching/game.exe/actor_resources.c`, with 120 passing synthetic
cases against original/rebuilt instructions and its independently linked C draft.
It emits the correct 1,524-byte length, but register allocation, face/alias loop
induction and the 160-versus-168-byte frame still differ. Do not count it as
matching or force the residual with padding, dummy work or exceptional flags.

The first pass always visits the selected hero, then the sentinel-terminated map
cast. It loads uncached models, creates/frees a temporary to relocate their
headers, and still reads that freed temporary before another allocation. Matching
filenames share a model pointer across the entire definition table, overwriting
even an existing alias cache. Map 12 permanently changes kind 0x65's filename to
`mati_m`, including when that definition already has a cached model.

Non-special uncached kinds receive at most six slots. Face palette coordinates
are decoded with a signed Y shift, rebased from slot five, and narrowed to shorts.
The texture page retains its upper bits; even slots add 128 to all four V bytes.
The second pass loads the hero archive first, then opens the NPC texture pack on
the first cast entry. Each assigned slot is consumed once; cached/aliased or
over-capacity kinds without an assigned slot skip their texture archive. Fixed
texture kinds still load normally. Each relocated TIM uploads once at its authored
coordinates, then again at the shifted coordinates, including an unconditional
CLUT upload using retained descriptor fields for a palette-less TIM.

Only the hero archive is freed individually; the stage pack owns NPC archives.
The final unload restores only the saved `PackedFiles` pointer, leaving the new
`FilePackSize`. If the cast is empty, no new pack was opened, so the unload frees
the incoming pack before restoring that same dangling pointer. This is retail
behavior, not a correction opportunity.

Fixtures exercise all three heroes, repeated kinds, alias cache replacement,
cached models, fixed kinds, slot overflow, map-12 names, zero/negative face counts,
signed coordinate overflow, empty archives and three deferred-sync settings.
The real allocator, model setup/free, pack relocation/free, TIM parser and SDK
string/page code execute; file transport/existence and GPU calls are boundaries.
Full heap state and GPU-upload records agree. No ordinary-play proof is claimed.

Next: actor drawing/lifetime/control and the existing motion/AI/physics oracles.
Revisit the documented loader and collision-helper compiler residuals with new
evidence; source recovery and all executable/module boundaries remain incomplete.


Resource-loader draft and fixtures committed as `e6dd3ff` (Codex). `FindActor`
(`8001c4c8`, 624 bytes) and `FindAimTarget` (`8001c738`, 440 bytes) now match
as C under the normal compiler profile, adding two functions / 1,064 bytes.
T1's separate kind/nearest helpers provide context; T2 combines two query modes
and has different filtering and distance arithmetic.

`FindActor` treats absolute values 0..255 as kinds, returning the first match
without reading the origin, health, suspension flags or player pointer. Larger
magnitudes select the nearest actor within the inclusive radius, excluding self
and bit 8. Negative ranges also exclude the player, nonpositive health and kind
groups 0x00/0x10/0x60. These filters do not apply to negative kind queries.
Distances include Y, use wrapping full-word products/sums and SDK `SquareRoot0`;
only X/Z have the signed absolute-value 32767 guard. INT_MIN's wrapping absolute
value is preserved. Strict nearer comparisons keep the first actor on ties.

Aim selection obtains the world point of model part one even for an empty
registry. It excludes self, bit 8 and states 10/11, without a health/kind filter.
Its X/Z guard is inclusive 16000. `VectorNormal` narrows components to signed
shorts through GTE input registers and returns their squared length, not its
square root; this determines closest-target ranking. The cone compares the
wrapping horizontal dot against 0xddb3d7 strictly, ignoring direction Y.

`check_actor_queries.py` passes 4,028 kind/range cases and 188 aim cases, plus all
1,000 existing private JP aim-target records, against original/rebuilt code.
Cases check tie order, exact cone threshold, health versus state filters, empty
and negative registry counts, overflow and Y narrowing. Actor/registry/input
bytes remain unchanged. SDK instructions execute with the existing PC oracle's
bounded LZCS/SQR/GPF implementation; only the bone-world-point result is supplied.
This does not prove bone transforms, full GTE or ordinary play.

Next: recover actor drawing/control and motion-action transitions, reusing the
existing T2 behavior oracles. Loader, collision-slot, file-lookup, save-state and
color-bank drafts retain their documented matching boundaries.


Actor queries committed as `5c35322` (Codex). Five action/context helpers at
`8001f304..8001f628` now match as one 804-byte C unit: change current action,
overlay current action, install an actor's context/change action, update horizontal
velocity, and commit the model's root X/Z position. No exceptional compiler flags
or artificial operations are used.

Changing a different action first resets attack contacts when state is nine and
the current motion has not completed a loop. A failed request other than 0x110
returns immediately without updating state, statistics or velocity. Missing 0x110
falls back to zero when unarmed, checking that second lookup; with bit 0x40 set
it falls back to 0x100 and deliberately ignores the second lookup's failure.
Accepted changes increment the player's 16-bit motion counter and derive the
byte state from the action's high byte. Repeating the current action still applies
the requested velocity mode but does not select a clip or increment the counter.

Overlay requests require motion count below four and use mask 0xe3e. A successful
overlay records the action marker, replaces the visible action/state and resets
loops, while retaining frame, base clip, velocity and statistics according to
the existing low-level overlay behavior. The actor wrapper installs motion,
rotation, actor and velocity globals without restoring their previous values;
it does not change the position global. Signed negative speed modes clear only
X/Z; zero preserves velocity; positive modes use clip speeds and current yaw.
Root commit queries part zero and writes only position X/Z, preserving Y and pad.

`check_actor_actions.py` passes 96 action/context, 36 overlay and nine velocity/root
cases, including failed fallback asymmetry, counter wrap, signed argument narrowing
and retained fields. The existing private JP actor oracle's 12,132 transitions
also pass original/rebuilt instructions, with full actor/model/control comparisons.
Its original tangent/contact boundaries are retained; selectors, overlay logic,
SDK trigonometry and movement arithmetic execute. Synthetic cases separately
supply selector outcomes and world points to isolate caller branches. Contact
implementation, bone transforms and ordinary play remain outside these checks.

Next: actor drawing/update and attack-contact/equipment lifetimes, followed by
AI/physics dispatch. Continue preserving the low-level action/overlay semantics
and use the existing weapon/runtime oracles. All outstanding nonmatching drafts
and the remaining executable/module recovery stay open.


Actor action changes committed as `4419ddf` (Codex). Equipment/contact recovery
now covers three exact C functions at `8001f768..8001fcbc` (1,364 bytes): equip
the current actor's weapon, set attack contacts, and exchange weapon model slots.
T1 APPEAR.C supplies algorithm context, but its modes, layouts and weapon-kind
dispatch differ. T2 instructions and existing JP weapon records determine this
implementation. No exceptional flags or artificial matching operations are used.

Equip modes zero/one toggle bit 0x40 only when the drawn state changes, exchanging
slots 0/3 for kind group 0x100 and both 0/3 and 1/4 for group 0x200. Zero/two
register nonzero-radius rows of the contiguous weapon group; repeated parts reuse
their collision slot, with the last row's center/radius/owner replacing earlier
values. Other modes disable registered weapon collisions. Mode two does not
change drawn state or model slots. The existing actor wrapper restores context.

Contacts read the attack definition before the drawn-state guard. Mode zero
activates only masked parts; all nonzero modes set all weapon collision flags
to 0xc000. Both stores replace the entire flags halfword. The original R3000
variable shift wraps bone indices modulo 32; fixtures include bones 32 and 63.
Only mode one calls the trail updater with NULL and clears four actor pointers.
That callee clears the trail activity halfword at 0xc2; it does not free memory.
Swap modes one/two conditionally clear/set bit 0x200000 and call the voice helper
before changing it. Other modes swap unconditionally, with signed-short indices.

`check_actor_equipment.py` passes 192 equip/context, 240 contact/trail and 144
swap/voice cases, plus all 23,920 operations from the existing private JP weapon
oracle. Full actor/model/collision/trail buffers and guards agree. Real collision
registration/compaction and null-point trail updates execute; voice output and
identity world transforms are explicit boundaries inherited from the old oracle.
Its historical `freed` counter counts trail-update calls, not allocator releases.
These checks do not establish bone transforms, audio playback or ordinary play.

Next: actor update/drawing and trail/collision lifetimes, then AI/physics dispatch.
All nonmatching compiler residuals and remaining executable/module recovery remain
open; matching coverage and behavior evidence stay separate from completion.


Weapon equipment/contact recovery committed as `a894744` (Codex). Three trail
routines at `8003c848..8003cb84` now match as 828 bytes of C: creation, sampling
or deactivation, and drawing/decay. The same payload supports weapon, projectile
and transformation ribbons. The effect allocator/list operations and final quad
submission remain unrecovered callees; the new source does not count them.

The payload contains sixteen 12-byte projected samples and six signed counters.
Creation registers the zeroed effect before setting interval four. Appending a
sample overwrites the next ring slot; after fifteen samples it advances the oldest
index instead of increasing the count. NULL sets only the interval to zero.
Sampling after that does not reactivate the ribbon or clear its finished marker.

Drawing compares the age before increment against the interval, then advances
the oldest index and decrements positive counts on decay. An empty stopped ribbon
becomes finished; removal happens after drawing and also honors a previously set
finished flag. The initial colors use the count before decay. Segment generation
starts one slot after oldest and omits the final prospective pair. It mutates the
second sample's edge coordinates using signed differences/right shifts, so later
segments and later calls observe that shrinkage. Quad texture fields are retained,
and ordering depth comes from the first sample without a clamp here.

`check_weapon_trails.py` passes 48 sampling, 240 decay/lifetime and six quad cases,
plus all 1,200 saved JP ribbon sequences / 175,759 operations. Checks cover signed
age/count edges, stop-versus-sampling retention, complete record/quad buffers and
draw-before-removal order. All thirteen images rebuild exactly; the 22 tool tests,
Python lint/format and existing equipment fixture pass. Effect allocation/list operations and
final packet submission are supplied boundaries, matching the old oracle's scope.
Projected sample generation, actual pool pressure, GPU output and ordinary play
remain outside this evidence.

Next: actor update/drawing and effect-pool/collision lifetimes, then AI/physics
dispatch. Keep the outstanding compiler residuals and all other executable/module
recovery open.


Ribbon recovery committed as `e1360e9` (Codex). Actor update orchestration at
`8001cbb8..8001d1d8` now matches as 1,568 bytes of C. T1's ControlHumanoid gives
useful head-tracking context, but T2's tick order, actor layout and pose policy
come from its own instructions. The normal compiler profile is unchanged.

Suspended actors set only CurrentActor. Other actors establish context, optionally
enable the water-avoidance probe for living nonplayers on eligible maps, run
physics, clear that option, run input/AI and state control, then update the root.
The incoming water option is retained until physics if no enabling condition
applies. This option is water avoidance, not general drop avoidance.

Players accumulate three-component velocity length and increment the 16-bit
effort statistic once when travel exceeds 2,000, retaining the remainder. The
same statistic also counts accepted action changes; its former motion_changes
name was too narrow. Ordinary offscreen actors skip posing, while states 7, 9,
10 and 11 still pose. Only visible actors enter the draw list and update feet or
head tracking; zero health and kind group 0x70 also suppress those tail operations.
Negative health is not treated as zero by this gate.

Foot queries preserve part selection, water-bottom offsets, full VECTOR copies
and terrain-height results in pad. Tracked-player retirement clears pitch/yaw
before state eligibility is considered. Head tracking preserves the signed-short
yaw sum, strict 1,800 cone, 900 yaw clamp, pitch narrowing before [-500,100]
clamping, and retention of the old pitch when the new pitch is zero.

`check_actor_update.py` passes 320 ordering/context, 432 visibility/foot,
30 travel and 793 head-tracking cases, plus all 10,000 existing private JP
actor-tail records. Real SDK square root and direction execute except explicit
angle edge cases. Physics, input/AI, state control, pose/projection, coordinates
and terrain remain supplied boundaries; these checks do not establish their
internal behavior, rendered results or ordinary play. All thirteen images rebuild
exactly and the existing action fixtures still pass after the statistic rename.

Next: recover actor state dispatch and physics/input bodies, then actor drawing
and remaining collision/effect lifetimes. Keep other executable/module recovery,
nonmatching compiler residuals and whole-game validation open.


Actor update recovery committed as `236ffec` (Codex). State dispatch at
`8001ee58..8001f304` now matches as 1,196 bytes of C. The dispatcher initializes
input and action/speed requests, prioritizes damage over falling over water, and
returns early for a nonzero signed-short water result. Its state handlers and
those three environment helpers remain original code, not newly recovered C.

Breathing is player-only, gated by swimming state or non-full breath. Hurt actions
0xa04/0xa16 drain immediately and then use the normal periodic underwater path.
Action 0x534 drains every six ticks; the other underwater cases use ten. Zero
breath damages health every three ticks, with signed-short health wrap retained.
Death updates height from model dimensions, immediately requests action 0xb08,
and still reaches state dispatch. Recovery increments the byte before capping
at 100, so 255 wraps to zero; action 0xb08 suppresses recovery.

The vibration caller proves its large-motor argument narrows to signed short
before the helper stores a byte; the former unsigned-char declaration was too
narrow. The helper itself remains byte-identical. The request at 8008eada is
shared by ordinary state dispatch and overlays, so CurrentOverlayAction is now
CurrentAction. Camera mode and script mode are full signed words at this caller,
not halfwords. Item-button edge checks retain first-button direction precedence,
action/state exclusions, and selection-before-sound order. State dispatch uses
the original table; changed action or any nonzero speed requests a final commit.

`check_actor_dispatch.py` passes 55 priority/action, 1,732 breathing and 488
camera/item cases, plus all 24,000 existing private JP dispatch records. Private
replay executes the original falling/water helpers and supplies the prior
oracle's state, damage, motion, ledge, recovery, dimensions, item and audio
boundaries. Owned cases also check negative ticks, byte/short wrap, full-width
camera/script gates and repeated death requests with synchronous motion changes.
These checks do not establish controller bodies, actual audio or ordinary play.

All thirteen images remain byte-exact. Existing pad, action and actor-update
fixtures pass with the declaration/name corrections. Next: recover falling/water
control and the larger physics/input bodies, then actor drawing, collision/effect
lifetimes and the remaining executable/module source. Whole-game completion and
ordinary-play evidence remain outstanding.


State dispatch recovery committed as `9ac515d` (Codex). Its falling and water
controllers now also match: `80021de8` (372 bytes) and `80022998` (1,100 bytes),
under the same compiler profile. The terrain height word at actor offset 0x110
is now named; the preceding word and later unknown terrain fields remain opaque.

Falling preserves ledge delegation, action exclusions, signed actor-height
doubling, and the strict terrain-height threshold. A zero-health actor near the
ground stops only vertical velocity. Other eligible actors request action 0x702
without replacing velocity. The pre-transition wall state enables every motion
part and starts at frame -5, even when the action change updates actor state.

Water control distinguishes shallow, wading, swimming and submerged depths.
Kind 0x75 bypasses it. Zero-health actors choose the appropriate drowning action,
jump to the selected clip's last frame and splash, unless already in either
drowning action. Living transitions preserve recovery, pitch reset, voice order,
entry displacement with signed wrap and the player-only camera reset. Swimming
always snaps Y to the surface and clears vertical velocity, even when the action
is unchanged and the function returns zero. Recovery may similarly move Y to
the bottom without resetting the frame if no action change follows.

Living water action changes update actor height and call with speed mode one,
but do not themselves overwrite the global speed request. Only the death branch
and delegated recovery may do that. Frame zero is applied only after a changed
action on a path marked for restart. Preserve those distinctions from a generic
water-state or physics implementation.

The dispatch fixture adds 720 falling and 139 water edge cases, including
pre-transition wall state, negative heights/health, unchanged-action side effects,
position/height/frame wrap, kind exclusions and request retention. All 24,000
saved JP dispatch records pass with the recovered helpers, as do the earlier
dispatcher cases. Motion selection, ledge/recovery, dimensions and effects/audio
remain explicit boundaries. Physics integration, state handlers and ordinary
play are not established by these checks.

Next: recover normal recovery/ledge transitions, damage handling and the larger
physics/input bodies, followed by actor drawing and remaining collision/effect
lifetimes. Other executable/module source and whole-game validation remain open.


The complete physics routine `8001d1d8..8001e318` now has a reviewed readable
draft in `nonmatching/game.exe/actor_physics.c`. It emits 4,476 bytes versus
4,416 and uses an 80-byte frame versus 104. The retail local VECTOR copy occupies
stack 0x28..0x34, while 0x18..0x24 and 0x38..0x3c have no observed accesses.
Register allocation and several branch/temporary expressions also differ.
Do not add dummy locals, padding or special flags to force those differences.
Matching coverage remains eighty-four functions / 26,372 text bytes.

Physics preserves X/Z/Y integration order, signed actor dimensions, full previous
position copies, fatal-fall division and velocity thresholds, hazard death,
water-depth halfword wrap, ceiling/wall/step handling, wall turn and motion-mask
gates, alternate body parts, weapon-hit precedence and sequential contact pushes.
In JP, a knockback angle overwrites the variable later controlling prop pushes;
angle zero enables a push even without an earlier prop landing. The draft retains
that behavior. TerrainProbe's floor, height, material, blocked direction and
combined corner-step masks are named; other terrain-node fields remain opaque.
Actor byte six is the selected hit-collision index. Audio/death names are caller-
level reconstructions and do not establish those callees' implementations.

`check_actor_physics.py` links the draft at a separate fixture address. Original
and draft agree on complete actor/position/model/contact/context buffers, terrain
cursors, selected results and boundary call order for all 17,250 existing JP
terrain updates and 20,000 contact responses, including 1,323 knockbacks. The
fixture reads saved records and MCDs in place. It also passes 331 owned cases for
signed widths/turns, health, water thresholds/wrap/fallback, fatal fall thresholds,
death/audio selection, hit precedence, body-part selection and the knockback/prop
interaction. Terrain, RNG, direction, velocity and collision iterator instructions
execute normally; world transforms, death/audio and knockback motion selection
remain supplied boundaries. No ordinary-play claim follows from these checks.

Next: recover the collision iterator and terrain query bodies supporting physics,
then resolve the remaining physics compiler differences, recovery/ledge/damage,
input/AI and actor drawing. All other executable/module source and complete-game
validation remain required. The goal is still active.


Physics reconstruction and its fixtures committed as `2c16a3a` (Codex).
The supporting iterator `8002edc4..8002ef04` now has a reviewed C draft in
`nonmatching/game.exe/collision_iterator.c`. It emits 320 bytes, equal to retail,
but eight instructions at `8002ee18..8002ee54` still differ: the initial cursor is
kept in a different register and the second candidate is formed from the first
candidate rather than the incoming cursor. The rest is byte-identical under
the normal compiler profile. No exceptional flags or assembly substitutions
are used. It does not increase matching coverage.

The routine resets a shared cursor for a null part; an unregistered part or zero
contact count returns without changing cursor/distance. Negative requests scan
the 64-bit contact mask in ascending order. Explicit nonnegative indices bypass
that mask and the active collision count, so retained slots beyond the active
prefix remain observable. Out-of-range requests still update the cursor but
retain distance. Differences use the low halfwords of the 32-bit positions and
leave the distance vector's pad untouched. The collision position's pad is the
computed contact count; offset 0x28 is now named contact_bits.

`check_collision_iterator.py` passes 317 owned gate, mask, direct-slot, signed-
distance and retained-field cases. It replays all 1,500 existing JP contact
sequences: 6,000 original contact-generation/compaction steps and 89,806 paired
iterator/direct queries, including retained inactive slots. It reproduces the
prior oracle's SDK matrix/transform boundaries; allocator, generator and cover
bodies execute original instructions. Those bodies and ordinary play are not
new source recovery. Next: resolve this small compiler difference while
recovering contact generation and terrain queries, then continue the remaining
physics and game-control work. The complete-game goal remains active.


Collision iterator review committed as `8d0f963` (Codex). Contact generation and
compaction now match exactly: `ComputeActorCollisions`, `8002e9e8..8002edc4`,
988 bytes in `src/game.exe/collision_compute.c`, under the normal compiler profile.
Matching coverage is eighty-five C functions / 27,360 text bytes in fifty units.

Removal fills holes from the last surviving slot and repairs the moved model's
index, preserving the inactive tail. Disabled slots retain position, mask and
count; enabled slots clear their mask, transform their offset and enter a signed-
short index list. A matrix and cached position share scratchpad 0x1f800000 in
separate phases, with the active list at 0x1f800020. Pairs sharing a nonnull owner
are skipped. Inclusive overlap checks retain Y/X/Z order, signed extent sums and
wrapped subtraction/INT_MIN abs behavior. Both bit masks and counts are updated.
These differ from T1's storage layout, result bytes and model flag rules.

The collision fixture now checks the rebuilt generator as well as the separately
linked iterator draft. All 1,500 saved JP sequences, 6,000 generation/compaction
steps and 89,806 iterator/direct-query pairs pass. Sixty-nine owned generation
cases add removal order, model index repair, frozen/retained buffers, shared/null
owners, inclusive bounds, signed extents, INT_MIN and dense 64-slot masks/counts.
Complete slot/model/scratchpad state and SDK call order agree. Dense all-overlap
generation exceeds the fixture's default 100,000-instruction budget, so these
calls use an explicit bounded 300,000 limit; other calls retain the default.
SDK world-matrix/local-screen/transform operations remain supplied boundaries.
No ordinary-play or complete collision subsystem claim is made.

Next: recover terrain queries supporting physics, resolve the remaining iterator
and physics compiler differences, then contact allocation/cover, recovery/ledge/
damage, input/AI and drawing. The full executable/module goal remains active.


Contact generation/compaction committed as `9bde982` (Codex). The terrain probe
`8002ded0..8002e1d4` now has a reviewed draft in
`nonmatching/game.exe/terrain_probe.c`. It emits 760 bytes against 772 with the
same 56-byte frame. Remaining differences include S4/S5 assignment, initial
table/store scheduling and the compiler retaining an option bit that retail
loads twice. Integer/short category, table-index ordering and bit-field option
representations were examined; no compiler-only padding, volatile option loads
or exceptional flags are used. The simple mask representation is retained.

The draft preserves centre and four-corner query order, material transition
direction, signed width, strict 500-unit step and width*4 thresholds, water
avoidance, lower/higher masks and cache reset at previous height >=2000 or
nonzero combined masks. Null results use the shared buffer and clear only its
previous material before cache decisions. The six original scratchpad stack
instructions are reviewed inline assembly (24 bytes), with a 24-byte call area
below saved SP at `0x1f8000fc`; provenance is recorded separately from T1.

The fixture passes 371 owned supplied-height cases, 144 synthetic-map cases and
17,250 sequential probes from the existing JP terrain oracle. Private replay
executes the original height body, seeds each map's initial cursor from the
preceding saved ray and carries actual probe cursors thereafter. It does not
claim new floor/ray or ordinary-play validation. Full results, cache/material/
index, query arguments, stack switching and saved registers agree. Matching
coverage remains eighty-five C functions / 27,360 text bytes.

Next: recover `GetTerrainHeight` (`8002d960..8002ded0`) and traversal/ray bodies,
using the existing terrain records and reviewed MCD layouts; resolve probe,
iterator and physics compiler differences. Contact allocation/cover and the
remaining game systems, executables/modules and complete-game validation are
still required. The goal remains active.


Terrain-probe reconstruction committed as `67f8d5c` (Codex). The supporting
height query now has a reviewed C draft, `nonmatching/game.exe/terrain_height.c`,
for `8002d960..8002ded0`. Its current output is 1,412 bytes against 1,392, with
the original 16-byte frame. In-place height-argument reuse reproduces the initial
division/register lifetime; remaining differences include cache/index register
allocation and the positive-dy containment branch. An explicit maximum-height
temporary/inline helper changed the frame to 24 bytes and kept node fields live
longer; neither variant is retained. Do not insert forced reloads or padding.

The query names the map header, cell descriptor, three quarter-bucket starts and
all node fields. It preserves division by ten, signed short query height/grid
indices/differences, exclusive upper bounds, signed occupancy-mask shifts and
the 0x8000/0xc000 slope modes. Flat masked holes stop scanning; nonzero slope
bits permit continuing. Base mode ignores occupancy and preserves the old index;
cache reuse requires a full -1 mask and reports local index zero for surface
queries. Early cell failures leave both cursor pointers untouched. A failed
node scan copies current to last, then clears current. Material 0x100 filtering
happens after a node is selected, so the last node and material remain observable.

`check_terrain_height.py` passes 921 owned arithmetic/mask/slope/bucket/cache
cases. It also replays both existing JP terrain datasets completely. Each has
46,000 floor queries, 11,500 rays and 17,250 probes; the search dataset adds
11,500 traversals. Original ray/traversal/probe bodies call the separately linked
height draft through a fixture-only entry redirect. Actual cursor state carries
through every record; complete context and saved results agree. VectorNormal's
bounded original-oracle GTE operations remain supplied, and no ordinary-play
claim is made. Matching coverage stays eighty-five C functions / 27,360 bytes.

Next: resolve the height/probe compiler differences and recover traversal/ray,
contact allocation/cover and remaining physics. Continue through the outstanding
game-control systems, other executable/module source and full-game validation.
The complete-game goal remains active.


Height-query reconstruction committed as `dd83853` (Codex). `TraceTerrainRay`
(`8002e654..8002e8f8`, 676 bytes) now matches exactly in `src/game.exe/terrain_ray.c`.
Matching coverage is eighty-six C functions / 28,036 bytes in fifty-one units.
The routine preserves complete vector copies, signed input-count narrowing,
normalized 256-unit steps for nonpositive counts, unsigned length/256 selection,
small-horizontal-step cache bypass, asymmetric submerged/water transitions and
unconditional blocked-position backtracking. Its postdecrement count test advances
once even when the previous remaining count is zero.

`TraverseTerrainRay` (`8002e1d4..8002e654`) has a reviewed draft. Its boundary
selection, signed divisions, minimum step, halfword count wrap, position update,
500-unit cache reset and conditional backtracking agree with retail. A separate
chosen-step variable preserves both axis candidates and reproduces the register
choices. The draft emits 1,148 bytes against 1,152 with the same 48-byte frame.
One `lui` is moved into the first-query branch delay slot rather than retaining
retail's duplicate at `8002e62c`; epilogue addresses consequently shift. Early
returns, a common return label and a positive initial-query block were examined.
Do not add a forced instruction or barrier for this difference.

`check_terrain_rays.py` passes 809 owned map/normalization/count/material/boundary/
skip cases. Extreme normalized vectors preserve the SDK's signed-add exceptions
at `8006fe70`/`8006fe74` before any shared result or terrain query. Scripted height
responses expose the traversal's zero-occupancy-mask skip branch, which ordinary
successful surface queries do not return; these cases are not ordinary map play.
Both existing JP terrain datasets pass rebuilt ray and separately linked traversal
instructions: 46,000 floors, 11,500 rays and 17,250 probes in each, with 11,500
additional traversals in the search dataset. Both shared VECTOR buffers and pads
are compared. Original height code and the bounded prior GTE model remain the
fixture boundaries. No ordinary-play claim follows from this work.

Next: resolve the traversal, height and probe compiler differences, recover
contact allocation/cover and complete the physics dependencies; continue actor
recovery/ledge/damage, input/AI, game-control and the remaining executables/modules.
The full-game goal remains active.


Terrain ray/traversal work committed as `4afa07e` (Codex). The nearby-object
query `FindNearbyCollision` (`8002ef04..8002f05c`, 344 bytes) now matches exactly
in `src/game.exe/collision_nearby.c`. Matching coverage is eighty-seven C
functions / 28,380 text bytes in fifty-two units. Nonnull initialization stores
the origin pointer and narrowed excluded index, clears the cached result to -1
and returns without scanning. Null calls refresh only on ticks divisible by 64;
other ticks return the signed cached index without validating it. Refresh picks
the first eligible object with strict X/Y/Z absolute differences below 2000.
Only flag mask 0x8240 excludes object records; the removed flag 0x400 does not.
Wrapped INT_MIN absolute differences pass, and negative active counts return
index zero rather than the empty-table -1. These original edges are retained.

The collision fixture passes 163 new pointer/flag/count/coordinate/cache cases,
including live origin movement and stale results after table changes. Private
replay now also redirects allocation to its reviewed draft and compares complete
context and retained slot/model buffers after allocation/removal and nearby
queries. All 1,500 existing JP sequences pass: 6,000 generation updates, 89,806
iterator/direct-query pairs, 52,748 allocation/removal calls and 19,500 nearby
initialization/query calls. The 317 iterator and 69 generation cases still pass.
SDK transforms remain bounded supplied operations; this is not ordinary play.

Allocation still emits 236 bytes against 240, missing the retail load-to-saved-
register copy. Unsigned-count/signed-index separation (as in T1), int return or
index types, an explicit slot pointer, early count loading and separate increment
were examined without an exact natural match. The existing simple draft is kept;
no padding, barriers or exceptional flags were added. Next: recover model world/
screen-point helpers, then remaining physics, actor recovery/ledge/damage, input/
AI, game-control and the other executable/module source. Resolve outstanding
compiler differences and complete-game validation; the goal remains active.


Nearby-object/allocation replay work committed as `f21e18a` (Codex). Both model
coordinate helpers now match in `src/game.exe/model_points.c`: GetModelWorldPoint
(`8002f05c`, 88 bytes) and GetModelScreenPoint (`8002f0b4`, 104 bytes). They obtain
world/local-screen matrices respectively, install that matrix, and use the shared
ProjectionOrigin when the offset is null. The world helper returns a shared VECTOR
and preserves pad. The screen helper returns a separate shared SVECTOR, stores
packed X/Y and the signed SDK result shifted right two then narrowed to short,
and preserves pad. Neither adds culling or restores the previously installed matrix.
Matching coverage is eighty-nine C functions / 28,572 text bytes in fifty-three units.

`check_model_draw.py` adds 108 original/rebuilt helper cases for default/custom/
output-alias offsets, separate result buffers, pad/guard preservation, SDK call
order, matrix publication and signed result edges. Negative/extreme SDK return
values are supplied ABI boundaries, not claims about normal GTE output. Existing
38 projection, 21 sprite and 132 draw-dispatch cases pass. Coordinate transforms
and projection remain supplied, so these do not establish full GTE or ordinary
play. Next: continue actor recovery/ledge/damage and input/AI, resolve remaining
compiler differences, then the remaining game systems, executable/module source
and whole-game validation. The goal remains active.


Model-coordinate helpers committed as `cc44b9d` (Codex). Defeat accounting now
matches exactly: `RecordActorDefeat`, `8002d4f8..8002d63c`, 324 bytes, in
`src/game.exe/actor_defeat.c`. The old `KillActor(Actor *, short)` name/prototype
was incorrect: the second argument is the killer Actor pointer and the routine
only updates mission statistics and, for player stealth kills, ScriptMode. The
physics draft's null-killer call is corrected without changing its instructions.
Statistics bytes 5/6/7/9 are now killed/stealth/combat/innocent counts; unknown
bytes retain their offsets. Matching coverage is ninety C functions / 28,896
text bytes in fifty-four units.

The routine excludes category 0x70; 0x10/0x60 only credit player-caused deaths
as innocent kills, except player kind 2 on maps >=12 counts combat instead.
Other nonplayer victims increment killed regardless of killer; player kills
then select combat versus stealth by the victim's weapon-drawn flag. Counter
increments wrap at eight bits, repeated calls count again, and health is neither
read nor changed. `check_actor_recovery.py` passes 2,304 paired defeat calls
covering all kinds, attribution, map boundaries, byte wrap and repeated calls.

`nonmatching/game.exe/actor_recover.c` reconstructs `8001f628..8001f728`. It
commits root X/Z only for states 0, 1 and 9 before selecting dead/crouched/ready/
normal action; nonzero negative health is alive. Crouching compares the signed
height halfword against terrain height. Action speed becomes one, all motion
mask bits become set and pitch/roll clear while yaw/pad remain. The draft emits
256 bytes with the original 24-byte frame. Final constant/global-pointer
scheduling and branch delay slots differ. Separate rotation assignments, tail
ordering, nested condition and ternary forms were examined; no forced scheduling
or exceptional compiler flags are retained.

The recovery fixture passes 616 owned state/health/crouch/retained-field cases.
All 7,000 existing JP scene operations pass: 2,032 matrix queries, 971 updates,
962 direct translations, 1,041 epoch ticks, 1,014 recovery calls and 980 root
commits. Actual SDK coordinate caching, matrix setup and RotTrans execute with
the existing oracle's bounded MVMVA model. The matching world-point/root wrappers
run, and the recovery draft is linked separately. Complete coordinate/actor/
context/shared-point/GTE-boundary state is compared while carrying state across
records. SDK source itself remains unrecovered and this is not ordinary play.
The physics fixture still passes 331 owned cases after the binding correction.

Next: resolve recovery and other compiler differences while recovering damage,
ledge and input/AI control; continue remaining GAME.EXE systems, all other
executable/module source and whole-game validation. The goal remains active.


Recovery/defeat/scene work committed as `b225513` (Codex). Recovery now matches
all 256 bytes at `8001f628`: each branch keeps its action and speed stores
paired, following the T1 reconstructed SET_MOTION idiom. The former common
speed store changed GCC's instruction scheduling. No compiler exception,
barrier or padding is needed. The source moves to `src/game.exe/actor_recover.c`;
all 616 owned cases and 7,000 private scene operations pass rebuilt instructions.

`UpdateCurrentActorLedge`, `80026100..800265e4`, also matches exactly: 1,252
text bytes and its 68-byte jump table at `80012564`, in `actor_ledge.c`.
It runs both lateral terrain queries before masking input, distinguishes
player/nonplayer catch completion, resets camera mode 19 only for the camera
actor, uses signed short cached check values and returns, and retains down/up/
right/left input priority. Releasing a direction can override a failed shimmy
check's falling request. Release descent keeps its own incrementing Y even
when a successful check adjusts actor Y. Climb motion retains frame 40,
signed duration-halving and terrain-height gates. Matching coverage is now
ninety-two functions / 30,404 text bytes / fifty-six units, plus 124 C rodata bytes.

`ControlCurrentActorLedge`, `80021f5c..800227d8`, has a readable draft in
`nonmatching/game.exe/actor_ledge_entry.c`. It emits 2,164 bytes against 2,172,
with a 96-byte frame against 120. Retail's local SVECTOR begins at sp+32
instead of sp+16; loop pointer spills and register allocation also differ.
The leading 16-byte local extent is unexplained; do not add dummy storage or
forced scheduling. The routine returns short, not void. The positional sound
helper's first argument is VECTOR *, not Actor *; existing null calls retain
their instructions. Its body and rumble remain unrecovered boundaries.

Entry preserves signed width/height, wrapped abs including INT_MIN, initial
floor gating, the three-angle probe fan, ordered material transitions and
centre-node capture even when that probe fails eligibility. A cardinal retry
discards its centre node and requires equal outer heights. The two-of-three
exception requires an unmasked centre rectangle at least 200 units in both
axes. Existing hangs adjust Y without selecting an action or emitting sound.
New grabs search up to fifteen distances, use the earlier offset on success,
and retain the map-23 story/save-bit trigger and truncating coordinate division.

`check_actor_ledge.py` passes 188 owned entry and 312 controller edge cases.
All 32,200 existing JP ledge records pass (23,000 entry, 9,200 control), comparing
complete actor/model/control/context buffers, terrain state and boundary/query
order. The matching controller calls the separately linked entry draft. Actual
terrain, movement, motion selection and recovery instructions execute; root
commitment, audio, rumble and tangents are supplied as in the existing oracle.
The shared motion-library loader also passes all 12,132 saved actor transitions.
No assets, records or generated analysis enter Git; these are instruction
fixtures, not ordinary-play validation. All thirteen images remain byte-exact.

Next: recover positional audio/rumble and damage/input/AI control while resolving
entry, terrain, collision and physics compiler differences. Continue all remaining
GAME.EXE systems, other executable/module source and whole-game validation.
The complete-game goal remains active.


Recovery/ledge work committed as `0991226` (Codex). Four feedback routines now
match under the standard compiler profile: PlayActorVoice (`8001ec68`, 76),
PlayActorSound (`8001ecb4`, 420), RumbleActor (`8001fcbc`, 104), and
PlaySoundEffect (`80016a14`, 392). Matching coverage is ninety-six C functions /
31,396 text bytes / fifty-nine units, with 124 C rodata bytes. All thirteen images
remain byte-exact. Explicit listener-position caching avoids alias-driven reloads;
a four-field level record and scalar reuse reproduce playback's stack stores,
register lifetime and signed result conversion without padding or special flags.

Voice IDs below signed 16 receive the actor's voice-bank nibble, including
negative IDs. Positional sound requires a camera actor even for null sources;
null or identical position pointers bypass distance and direction calculations.
Equal coordinates in distinct objects still run those calculations. Spatial
bounds are X/Z 32767 and Y 16383 inclusive, with wrapped abs and squared sums.
Distance is the SDK square root shifted four, capped by ModelDepthLimit; yaw
subtraction and packed direction are not normalized. Extreme INT_MIN X or Z
passes wrapped abs then traps in the actual ratan2 division at `80070be0` or
`80070c68`. This original behavior is preserved.

Playback treats every negative int sound ID as all-key-off. Programs >=5,
tones 6..9 use a signed wrapped 30-tick cooldown. Packed level masks to seven
bits, scales by the signed global level and pans through rsin. All key-on
attempts update the program timestamp and advance the signed short voice slot,
even if the SDK returns an error; slots reaching 24 reset to 4. Rumble is gated
only by actor/player pointer equality. Strength*63 and duration*5 narrow to
short before choosing the small motor and passing the byte-valued large motor.
The existing vibration-disabled flag remains enforced by SetPadVibration.

`check_audio.py` passes 528 rumble, 120 voice-bank, 620 playback and 92 spatial
cases, including the exact INT_MIN exception boundaries. All 8,000 existing JP
audio records pass: 2,672 playback, 2,653 spatial, 2,675 ambient. Actual SDK
SquareRoot0/ratan2/rsin, RNG and original ambient instructions execute; the
existing bounded leading-zero GTE model and SPU key-on/off replies are supplied.
Full retained buffers, voice/program state, RNG, SDK arguments and call order
are compared. The ambient source, SPU internals and hardware output remain
unrecovered/unvalidated; this is not ordinary-play evidence.

Next: damage and input/AI control, actor drawing and remaining collision/effect
lifetimes. Resolve entry/terrain/collision/physics compiler differences, recover
all remaining GAME.EXE systems and other executable/module source, then complete
the boundary and whole-game validation audits. The complete-game goal is active.


Actor feedback work committed as `4bd9a97` (Codex). The complete damage
controller, `800202bc..80021de8`, now matches all 6,956 text bytes and its
120-byte jump table at `800122b4`. `IsActorStealthVulnerable`,
`800200d4..80020150`, matches another 124 bytes. Both are in `src/game.exe`;
matching coverage is ninety-eight C functions / 38,476 text bytes / sixty-one
units, plus 244 C rodata bytes. All thirteen images remain byte-exact.

The controller preserves player/control/action gates, item hiding and weapon
contact ordering, object-type fallthrough, root publication, direction timing,
short ray-vector narrowing, RNG and parry thresholds, signed skill remainder,
armor scaling and NPC/player damage attribution. Drain attacks decrement the
attacker's health and wrap their statistics byte. Defeat accounting precedes
resurrection; water determines healing versus the resurrection routine. Death
motion selection can change state before the later water-action override.
Animal overrides, map-12 blood suppression and player death-track selection
retain their order. Map 19 doubles inventory slots 1..20 with byte wrapping and
twenty sound calls on its first trigger, then clears those slots on later hits.

Exact compilation follows the retail switch order and reuses its short working
value for inventory indexing, ray steps and parry results. Yaw updates
in movement arguments, inline resurrection branches and paired action/speed
stores recover the original allocation/scheduling without special flags,
padding or generated assembly. The attack power byte, armor flag byte and drain
counter now have names; their surrounding layouts retain the original offsets.
The damage death-music path is a separate string address from the physics path.
The health-display boundary takes Actor *, as confirmed by the callee.

`check_actor_damage.py` passes 408 owned damage cases, 2,048 eligibility cases
and all 41,400 existing JP damage records on 23 maps. It reuses the existing
damage oracle, motion-library loader and MCD relocation, comparing complete
retained actor/model/control/context buffers, collision/terrain state, RNG,
saved registers and call order. Actual motion selection, terrain, direction,
velocity and RNG execute. Root publication, feedback, effects and defeat
handling retain the prior oracle's supplied boundaries; parameter traces add
checks beyond the saved call schema. No assets or generated exports enter
Git. These checks establish instruction behavior, not ordinary play.

Next: input/AI and remaining action handlers, actor drawing and collision/effect
lifetimes. Resolve entry/terrain/collision/physics compiler differences and
continue all other GAME.EXE systems, executables/modules and whole-game
capture/replay validation. The complete-game goal remains active.


Damage/stealth work committed as `457231f` (Codex). AI assignment now matches
`8002fb20..8002fce4` (452 text bytes, 72-byte table at `8001299c`), and the
disabled, player-one, player-two and stationary input entries match another
112 bytes. Matching coverage is 103 C functions / 39,040 text bytes /
sixty-four units, plus 316 C rodata bytes. All thirteen images remain byte-exact.

T2's single registration table replaces T1's four direct-index tables. Modes
0..2 change only the first callback; modes >=3 scan all four masked nibbles and
return perception flag 16. Missions 2, 3, 9, 10, 11, 12, 16, 18 and 19 may
change look-around to sleep at GameDifficulty 3 (one RNG draw) or sleep to
look-around at GameDifficulty 1 (no RNG). The original unbounded registry scan,
signed index conversions and callback identities remain unchanged. Thinking
slots now have a short-returning function-pointer type instead of void *.

`check_actor_thinking.py` passes 1,848 owned assignment cases and all 31,104
saved JP assignments, comparing complete thinking buffers, preserved slots,
RNG seed/call order, globals and saved registers. Another 66 cases execute the
actual pad decoder through both actor-controller wrappers, checking signed
returns, actor-axis writes, retained history and the other port. Disabled and
stationary remain distinct functions and read no actor/pad state. Actor-creation
and pad regression fixtures also pass; no ordinary-play claim follows.

Next: recover the AI state-transition/behavior dispatcher and its idle,
perception, combat and search programs using the existing behavior/runtime
oracles, alongside remaining action handlers, drawing and effects. Resolve the
remaining nonmatching code, other executable/module source and whole-game
capture/replay validation. The complete-game goal remains active.

AI assignment/controller entries committed as `7e46e62` (Codex). Idle AI now
matches six more complete functions: movement input (`80031e74`, 500 bytes),
item input (`80032a88`, 24), look-around (`80032b54`, 424), wandering
(`80032cfc`, 1,124), sleeping (`80033168`, 556) and watch (`80033fd8`, 452).
These 3,080 bytes bring coverage to 109 C functions / 42,120 text bytes in
seventy units. C rodata remains 316 bytes; all thirteen images are byte-exact.

The thinking record now exposes verified timer/state, angle, terrain, distance,
visibility and packed-input offsets while retaining its 92-byte size and four
callback slots. Look-around preserves byte wrapping and freezes during action
0x707. Wandering preserves the asymmetric X/Z distance expression and its RNG
short-circuit order, 700/turn packed sidesteps, retained destination padding and
branch-decision codes. Steering uses two/three times turn speed for turn/forward
thresholds and 600/turn + 1 sidesteps from cached flank heights. These differ
from T1's tolerances, probes and timing. Zero turn speed still traps where retail
divides; negative quotients retain their original packed-word effects.

Sleeping retains strict 5,000-unit home bounds, the INT_MIN absolute-value edge,
signed 16-bit wait wrapping, failed-action fallback, alert/poison gates and full
VECTOR destination copies on wake. Watch retains script look-around fallback,
notice-position bearing, signed facing/distance tests, GameDifficulty-1 item
selection and both ordered RNG draws; selection does not consume inventory.

`check_actor_idle.py` passes 2,992 owned edge/retention cases and reuses all
320,000 saved JP sentry updates, 20,000 wandering cases, 20,000 steering cases
and 25,400 sleep records. Sentry state and RNG persist between updates. RNG,
direction, movement and item helpers execute directly; private sleep also runs
actual motion selection with the prior oracle's tangent/contact boundaries.
Full actor/thinking/context buffers, sleep model/control buffers, RNG traces,
action arguments and saved registers are checked. Supplied action changes in
sentry/idle recordings remain explicit. The 20,000 forced-input fragment records
are not covered by this recovery. No ordinary-play claim follows these fixtures.
All 22 tool tests/Python lint and actor assignment/creation regressions pass.

Next: recover patrol, perception and remaining AI program dependencies, then
the complete state-transition dispatcher using existing behavior/runtime records.
Remaining action handlers, drawing/effects, nonmatching compiler boundaries,
other executable/module source and whole-game capture/replay remain open.
The complete-game goal remains active.

Idle AI committed as `c095cc9` (Codex). Patrol route input now matches
`800322ac..800327a8` (1,276 bytes), with the registered patrol wrapper at
`80033850..80033928` (216). Coverage reaches 111 C functions / 43,612 text bytes
in seventy-two units. All thirteen images remain byte-exact; C rodata is 316
bytes and reviewed handwritten coverage is unchanged.

The inline ActorPatrol at actor offset 0xd8 has signed index/wait halfwords and
a waypoint pointer. Waypoints are twelve bytes; arrival reads a byte turn code
at +8 and signed pause at +10, advances the index before handling the old point,
and loops on pause -1. A zero pause advances without applying the turn code.
Retained input ticks precede the signed post-decrement pause check, but the
`rand() % 18000 == 0` taunt check and target-distance calculation precede both timers.
The 32,767-axis cutoff, 500-unit arrival test, signed timers, byte turn duration
and distinct 600/turn and 1100/turn forced inputs match retail exactly. The
route/position argument and current actor/thinking globals remain distinct.

The wrapper retains its unused player-distance square-root call before the
forced-input gate. An armed, living actor requests action 0x701 before route
processing; the route may then request 0x707. `check_actor_patrol.py` passes
1,187 route/arithmetic/retention cases, 24 wrapper cases, three zero-speed traps
and all 100,000 saved JP patrol steps with persistent route state and RNG.
It reuses the existing patrol oracle, idle fixture context and bounded SDK GTE
hook. Real direction/square-root/RNG execute; action changes remain supplied.
Whole buffers, route bytes, call order, RNG and saved registers are checked.
All 22 tool tests/Python checks and idle/assignment/creation regressions pass.

Next: remaining AI helpers and perception/notice/combat/search programs, then
complete the dispatcher (`8002fce4`) and existing behavior/runtime replay.
The unrelated helper at `80033394` precedes patrol but is not part of its
216-byte callback. The complete-game goal remains active, including the other
systems, executables/modules, nonmatching code and ordinary-play verification.

Patrol recovery committed as `0f0f12c` (Codex). Alert reset (`80031574`, 72
bytes), alert raising (`800315bc`, 200) and radar value (`80032204`, 168) now
match. Coverage is 114 C functions / 44,052 text bytes / seventy-five units,
316 C rodata bytes and six C small-data bytes. All thirteen images remain exact.
The build/matcher now own `.sdata` separately with its exact length; the reset's
six-byte initializer at `8008e850` leaves the two following padding bytes raw.
The alert-raising table at `8008e840` remains distinct original data.

Alert helpers retain unchecked difficulty indices, signed shifts and halfword
wrapping, including negating -32768. Radar retains INT_MAX/no-value sentinels,
asymmetric signed bounds, wrapped multiplication and truncating division.
The victory program at `8003292c` is reconstructed under `nonmatching/`: its
348-byte output differs only in four frame instructions (24-byte frame/RA+16
versus retail 32/RA+24). No artificial padding is added. The shared behavior byte
at thinking +6 now has a name; victory uses marker 100 and four phases.

`check_actor_status.py` passes 80 alert, 180 radar and 2,400 victory cases plus
all 40,000 complete-function records in `jp-status-oracle.jsonl`. It checks
stack/table identity and retained padding, signed/overflow boundaries, complete
retained state, RNG, action order and saved registers. RNG executes directly;
victory action changes remain supplied as in the existing oracle. The 20,000
advance/visibility dispatcher fragments remain explicitly excluded. All 23
tool tests, Python lint/format checks and damage/idle/assignment regressions pass.
No ordinary-play evidence is implied.

Difficulty-label correction: the retail loader at `8002f6f4` computes
`GameDifficulty = 3 - SaveState->difficulty_option` (`8002f71c..8002f748`).
Earlier easy/hard labels borrowed from the PC frontend were not established by
retail evidence and have been replaced above with actual numeric values. Menu
option labels/order still need verification. Matching source and instruction
fixtures already used numeric values and are unchanged by this correction.

Next: remaining AI helpers, perception and notice/combat/search programs, then
the complete state-transition dispatcher and its existing behavior/runtime
records. Resolve victory and other nonmatching compiler differences, remaining
GAME.EXE systems, other executable/module source and whole-game capture/replay.
The complete-game goal remains active.

Alert/radar recovery committed as `8d7b5cb` (Codex). Five further helpers match:
GetMoveVector (`8002f374`, 180 bytes), SetActorAlertPosition (`80031684`, 100),
GetFlatMoveSpeed (`800316e8`, 64), IsInsideOpenRange (`80031728`, 32) and
GetActorCommandInput (`800327a8`, 100). Coverage reaches 119 C functions /
44,528 text bytes / eighty units; C data and handwritten totals are unchanged.
All thirteen images remain byte-exact.

The full vector retains unshifted signed products, clears Y and preserves pad;
the short-vector wrapper delegates to GetMoveSpeed then clears Y. Alert-position
publishing calls the timer helper before copying all four VECTOR words, then
marks pad as valid. Commands narrow the ID, select the separate jumping table
only for 0x910, and run the recovered SetCommand/UpdatePadHistory normally.

The chase draft (`80032068`, 412 bytes) is under `nonmatching/`: all instructions
match except twelve frame/RA/saved-register offsets, with frame 40 versus 48.
It exposes thinking +0x34 as chase_offset and preserves the original target
argument/current context, strict 500-axis bounds, INT_MIN abs behavior, signed
reach cutoff, one-shot random offset and steering using the old offset on its
creation tick. T2's rotation/truncation and forward-input override differ from
T1's ChasetoTarget. No compiler-only padding is added to force the frame.

`check_actor_ai_helpers.py` passes 392 vector, 216 range, 63 alert-position,
208 command/history and 51 chase cases. It reuses the existing instruction
fixture, real trig/RNG/steering/pad routines and a separately linked chase draft.
Checks include exact retained buffers, current/target separation, pad/source
aliasing, updated-alert-before-copy, saved registers and call arguments/order.
All 23 tool tests, Python checks and status/idle/pad regressions pass. These
owned fixtures are not ordinary play; full existing behavior/runtime replay
still depends on recovering the complete AI dispatcher and program bodies.

Next: sight/perception (`80031748`), the remaining notice/combat/search programs
and complete state transitions, then the existing behavior/runtime records.
The full-game goal and other previously recorded source/runtime boundaries remain open.

AI movement/command helpers committed as `8d58134` (Codex). The complete
sight routine (`80031748..80031e74`, 1,836 bytes) is now reconstructed under
`nonmatching/`. Its only 37 instruction differences are stack-relative:
104-byte frame versus retail 120, with position/step/saved slots sixteen bytes
lower. All branches, register allocation, arithmetic and call instructions match.
No artificial unused vector or stack padding is introduced. Coverage remains
119 C functions / 44,528 text bytes; all thirteen images remain byte-exact.

The routine updates distance and both bearings before its 32-tick scheduling
check. Thinking +0x0c is now player_angle. T2 uses stance-dependent range records,
the *previous* forget range before updating notice ranges, 700/350 view angles,
weapon-specific vertical/recognition tests, nearby-cover halving and scripted
last-seen destination publication. The passed actor, CurrentActor and PlayerActor
are deliberately distinct. Heights are interpreted as signed halfwords here.
Ray components narrow to short before repeated arithmetic halving to at most
100; the terrain cache is cleared before the actual ray. Full destination VECTOR
copies preserve the target pad word.

`check_actor_sight.py` passes 243 owned cases (including the SDK ratan2 break-7
path for delta X=INT_MIN/Z=0) and all 34,500 existing JP sight records on 23 maps.
It reuses `sight-oracle.py`, the existing MCD loader and bounded SquareRoot0/GTE
hook. Private replay executes real terrain rays and height queries; nearby cover
remains supplied as in the saved oracle. Owned cases separately supply clear or
blocked rays to expose range, script, stance, water-height and context boundaries.
Whole actor/target/player/context buffers, range records, terrain caches/results,
ray arguments, square-root calls and saved registers are compared. The fixture
uses the existing oracle's five-million-instruction bound for long terrain rays.
All 23 tool tests/Python checks and AI-helper/assignment regressions pass.
These instruction records do not establish ordinary play.

Next: notice/corpse reaction (`80033394`), bait diversion/restore and remaining
combat/search programs; then the complete dispatcher with behavior/runtime
replay. Sight, chase, victory and the other documented compiler differences
still require resolution. Full GAME.EXE, other executable/module source and
ordinary-play verification remain in the active goal.

Sight recovery/replay committed as `70cd4d9` (Codex). Bait diversion setup
(`80032aa0`, 52 bytes) and idle restoration (`80032ad4`, 128) now match exactly.
Coverage is 121 C functions / 44,708 text bytes in eighty-one units. C data and
handwritten totals remain unchanged; all thirteen images remain byte-exact.
Thinking +0x30 is a retained bait VECTOR pointer. Setup changes only the first
callback, bait/target and six timer/state bytes. Restore scans the registration
table without a bound using the mission placement's low behavior nibble; it
preserves timers and the other three callbacks and applies no difficulty override.
The 24-byte ActorPlacement layout is verified by loading, spawning and restoring
callers, including the runtime actor index at +0x14.

`nonmatching/game.exe/actor_corpse_notice.c` reconstructs the complete corpse
notice routine (`80033394..80033850`). It emits 1,200 bytes against retail 1,212,
with frame 64 versus 96, an additional retail S1 save/initialization/restore and
remaining scheduling/register differences. No artificial local padding or dead
register machinery is added. The signed scan increment/remainder, zero-count
division trap, category/state/action gates, difficulty-3 suppression, three-axis
wrapped squared distance, 700-angle gate, half-height eye and short ray scaling
are retained. Successful discovery raises alert before voice, marks both actors,
copies the full corpse VECTOR into the observer's chase storage and resets six
timer/state bytes. The SDK square root returns 2996 for a 3000-unit axis distance;
the strict range boundary is tested against that actual result.

`check_actor_notice.py` passes 164 setup/restore and 72 owned corpse cases,
plus all 32,200 existing JP corpse records across 23 maps. It reuses the prior
oracle, MCD loader and bounded GTE hook; terrain queries execute directly.
Private replay supplies voice and alert callbacks as before; owned cases run
the matching alert helper. Full actor buffers, retained fields, scan wrapping,
terrain pointers/results, square-root inputs, callback order and saved registers
are compared. These are instruction fixtures, not ordinary-play validation.
All thirteen image checks, 23 tool tests, Python formatting/lint and the
AI-helper/assignment regressions pass for this increment.

Next: the full bait program (`80033928`) and existing JP bait oracle, followed
by notice/search/combat programs and complete AI dispatch/runtime replay. Resolve
the documented nonmatching routines and all remaining GAME.EXE/module/image
source and ordinary-play boundaries. The complete-game goal remains active.

Bait setup/corpse recovery committed as `8cffce3` (Codex). The complete bait
program (`80033928..80033fd8`) is now reconstructed under `nonmatching/`.
The draft emits 1,676 bytes against retail 1,712, with frame 72 versus 80,
register allocation/scheduling differences and an additional retail S6
save/initialization/restore. It remains outside matching coverage; no dead
register initialization or artificial stack padding is added to force a match.

Unlike T1's Think1target, T2 restores mission behavior on alert or recognition,
uses the actor ID to stagger its 32-tick scan, and executes stance/range/terrain
visibility checks. It uses horizontal wrapped squared distance without the
ordinary sight routine's 32767 cutoff, a 400-unit eye adjustment and half-height
crouch ray adjustment. A blocked ray ends the tick before bait pursuit. Other
failed perception gates still allow pursuit. The final 300/4000 horizontal and
2000 vertical thresholds preserve strict comparisons and SDK square-root
quantization. Null-bait fallback retains visibility. Alert restores the actor's
embedded callback/bait state but resets timers through CurrentActorThinking;
recognition restores through that thinking pointer and changes the actor's target.
These separate contexts are retained explicitly.

`check_actor_bait.py` passes 181 owned cases and all 3,000 existing JP bait
records with actual terrain queries. Checks include strict notice/recognition
bounds, wrapped distance/short-ray disagreement, signed heights and returns,
independent actor/thinking records, full retained buffers and registry identity.
Private replay supplies movement/look callbacks as before; four owned cases run
both recovered callbacks directly with real RNG. The saved generator's 12-byte
placement write is replayed with its history, while retail restoration correctly
uses 24-byte records; both machines compare callback identity separately from
the saved record's resume flag. No ordinary-play evidence is claimed.
All thirteen image checks, 23 tool tests, Python formatting/lint and the
bait-setup/corpse regression cases pass for this increment.

Next: investigate (`8003419c`), corpse reaction (`80034298`), flee/confusion and
combat/search programs, then the complete AI dispatcher and existing runtime
records. Matching C remains 121 functions / 44,708 text bytes; all remaining
source, compiler and whole-game validation boundaries stay in the active goal.

Full bait draft/replay committed as `a5b8a7e` (Codex). Four additional functions
now match exactly: investigation (`8003419c`, 252 bytes), fleeing (`80034590`,
352), confusion (`800346f0`, 328) and combo input (`80035740`, 308). Coverage
reaches 125 C functions / 45,948 text bytes in eighty-five units. C data and
handwritten totals are unchanged. Confusion ends at `80034838`; the following
eight-byte return-zero function is a separate unresolved entry, not padding or
part of its source coverage. AttackDefinition +4 is now combo_frame, verified
by retail's frame comparison and the existing attack-table parser.

Investigation preserves its remembered visibility, 512/turn+1 forced input and
cached flags. Flee uses the actor's flags instead, 1024/turn, a separate 15000
visibility cutoff and distinct <1000/>1000 direction/forced-turn boundaries.
Its decision-code stores, including intermediate overwritten values, remain
source-visible. Confusion preserves byte decrement wrapping, pause/phase
transitions, weapon-category steering and attack-edge suppression. State 9
delegates to the complete matching combo helper, whose byte frame check precedes
all range/RNG work. Strict reach/cone bounds, signed cone narrowing and the
GameDifficulty+1 division trap are preserved.

`nonmatching/game.exe/actor_corpse.c` reconstructs the complete 760-byte corpse
reaction (`80034298..80034590`). Exactly 22 instructions differ by the S0/S1/S2
register permutation; frame 32, branches, calls, arithmetic and other instructions
match. It remains outside matching coverage. It preserves draw-before-steer,
close-corpse alert/voice order, full home VECTOR publication, random idle callback
selection, the signed 300-tick approach timeout and phase-1 turn retention.

`check_actor_alert_programs.py` passes 1,290 owned cases: 185 investigate, 149
flee, 446 confusion, 227 corpse, 282 combo and one separate-context watch case.
All 100,000 existing JP alert records pass (20,000 per program), as do all 12,000
combo records from the JP combat oracle. The other combat-oracle programs remain
outside this fixture. Direction, square root, RNG, steering, item selection and
combo execute directly; private action, voice and alert callbacks retain the
original supplied boundaries. Owned corpse cases run the matching alert helper.
Whole actor/thinking/context state, retained target/weapon/attack data, home pad,
RNG/call order and four division-trap paths are checked. These are instruction
records, not ordinary-play validation.
All thirteen image checks, 23 tool tests, Python formatting/lint and the
damage/equipment regression fixtures pass for this increment.

Next: complete combat approach/guard/flank and attack-selection programs, search
and wait/pursuit, then the AI dispatcher and existing integrated runtime records.
Resolve the documented compiler differences and all remaining GAME.EXE, other
images/modules and ordinary-play evidence. The complete-game goal stays active.

Alert/combo recovery committed as `7022ed1` (Codex). Four combat functions
now match exactly: the wrapper (`80034840`, 308 bytes), home guard
(`800350fc`, 1,004), flank (`800354e8`, 600) and item chooser (`80035874`,
948). Coverage reaches 129 C functions / 48,808 text bytes in eighty-nine units.
The dispatch/probability/odds tables are named but remain original data.

The wrapper increments its byte timer with wrapping before dispatch on scheduled
ticks, then saturates it after a nonattack result unless state 9. Attack results
reset that timer even when the held attack button suppresses their returned edge.
Its signed weapon-category shift remains unchecked. The shared rotation phase
advances only through the wrapper, not direct weapon-program calls. Home guard
uses that distinction for ranged versus roaming behavior, wraps its return timer
and retains the early taunt return. Flank resets three offset coordinates but
retains VECTOR padding on the combo path. Visibility updates precede state gates.
The item chooser draws before each stock check, preserves ordered target masks
and always considers healing after allowed groups. Healing uses signed division
by two, unlike the arithmetic shift used elsewhere. Difficulty 3 skips all RNG.

`check_actor_combat.py` passes 664 owned cases (355 wrapper, 73 item, 145 home,
91 flank), including signed unchecked dispatch, callback-side state/timer changes,
separate thinking contexts, item priority, negative odd health limits, five
zero-divisor traps, SDK distance wrapping and retained actor/table buffers.
All 144,000 existing JP combat/tactics records pass: 12,000 item, 12,000 ranged,
and 30,000 each wrapper/approach/home/flank. Approach and weapon programs still
execute original assembly as caller/callee regressions; they are not additional
C recovery. Action changes retain the saved oracle's supplied boundary; RNG,
steering, combo/item input, command history and mathematical SDK code run directly.
No ordinary-play claim follows these instruction records.
All thirteen image checks, 23 tool tests, Python formatting/lint and the alert/
combo/shared-AI regressions pass. Next: full approach (`80034974`), weapon
programs, wait/search/pursuit and the AI dispatcher; all remaining images/modules,
compiler differences and whole-game validation remain in the active goal.

Combat tactics/items committed as `908d6c3` (Codex). The complete approach
program (`80034974..800350fc`, 1,928 bytes) now matches, bringing coverage to
130 C functions / 50,736 text bytes in ninety units. Its range data is two
five-short rows at `800836ac`, corroborated by the original base/displacement
accesses. Category 5 still runs past a row, sharing reach with the first close
value and reading the following -1 as its close limit. The masked four-bit
category differs from the combat wrapper's signed shift; neither is clamped.

Approach preserves item/attack early exits, burning-target chase engagement,
visibility thresholds, shared guard/defend paths, decision-code stores, RNG
order, unchecked remote item 5 selection and special 0xe0/0xe2/0xee behavior.
Its low-health comparison uses signed right shift, whereas the item chooser
uses division. Ranged attack alignment happens before held-attack suppression.
Far decisions use CurrentActorMotion, while taunt/fallback gates use the actor's
embedded motion; the contexts are deliberately not combined.

The combat fixture adds 1,490 owned approach cases, including threshold edges,
negative health, burning-target pursuit, signed category masking, yaw wrapping,
independent motion/thinking records and unstocked item selection. All 30,000
saved JP approach records pass through the recovered routine. The full owned
combat suite now passes 2,154 cases. All thirteen images, 23 tool tests and
Python formatting/lint pass. Weapon programs and chase still execute original
assembly in these matching-image runs; chase also has its separate verified
draft. No ordinary-play claim is made. Next: ranged (`80037e70`), then the
remaining weapon programs, wait/search/pursuit and full AI dispatch. The complete
game and all other image/module boundaries remain in the active goal.

Approach recovery committed as `1130960` (Codex). Ranged combat
(`80037e70..800382e8`, 1,144 bytes) and dog combat (`800382e8..800383fc`,
276) now match. Coverage reaches 132 C functions / 52,156 text bytes in
ninety-two units. The dog's true entry is `800382e8`, confirmed by the unarmed
call at `8003698c`; `800382ec` is its second instruction, not another entry.

Ranged behavior preserves the 1500..3000 inclusive interval, timer +10 wrapping,
stock-before-RNG checks, low weapon-byte distinction and extra swimming-target
chance. A failed extra chance skips far steering; turning/items can overwrite
an already chosen attack. Final attack alignment retains yaw wrapping without
suppressing held attack input; the wrapper handles that edge. The dog routine
retains its unreachable bark branch after the <30 phase test, byte wrapping,
state reset and close attack's early return. Its forced-input gate belongs to
the unarmed caller and is not added to the dog function.

The combat fixture passes 2,770 owned cases, including 456 ranged, 87 direct dog
and 73 dog-caller cases. All 184,000 available combat/tactics/dog records pass:
12,000 items, 12,000 ranged, 30,000 each fighter/approach/home/flank and 40,000
through the original unarmed dog caller. Original blade/heavy/unarmed code still
runs as caller/callee coverage, not recovered C. Action/voice requests retain
supplied boundaries; RNG, steering, combo/items, command history and mathematical
SDK code run directly. This does not establish ordinary play.
The function inventory had missed 42 already verified C entries; its metadata
now includes them, checked against linked symbol sizes and exact source-unit
extents. No existing reviewed size/name disagreed. All thirteen image checks,
23 tool tests, Python formatting/lint and inventory reconciliation pass.
Next: heavy (`80037538`, 2,360 bytes), blade (`80035c28`) and unarmed
(`8003694c`) programs, followed by wait/search/pursuit and full AI dispatch.
Resolve all nonmatching drafts, other images/modules and whole-game evidence;
the complete-game goal remains active.

Ranged/dog recovery committed as `4d5c82b` (Codex). Heavy-weapon combat
(`80037538..80037e70`, 2,360 bytes) now matches completely, bringing coverage
to 133 C functions / 54,516 text bytes in ninety-three units. Its jump input
retains the signed return, and retreat clears phase and three offset coordinates
through one captured thinking pointer, retaining VECTOR padding. Alignment uses
the actor's rotation pointer, while approach jumping uses CurrentActorMotion.
These separate contexts remain explicit.

The short ten-frame remainder, interim 555/10/777 diagnostic stores, wrapping
+10 timer, phase/flag gates, target-state override of item selection, 0xe1
special attack and command-history order are preserved. Direct attacks keep
held-button edges for the outer wrapper to handle. Difficulty zero can reach
item selection with the adjacent rotation phase as its unchecked divisor; a
zero phase reproduces the retail break-7 trap after the second RNG draw.

The fixture adds 1,060 owned heavy cases and passes the complete 3,830-case
owned combat suite. All 40,000 JP heavy records pass, as do the 90,000 affected
fighter/home/flank records replayed again through the new code. The previous
184,000 combat/tactics/dog records and these 40,000 heavy records are all
supported by the shared fixture. Remaining blade/unarmed code and chase still
execute original assembly in matching-image tests; separately verified chase
source remains nonmatching. Action/voice boundaries are supplied, not evidence
of full presentation or ordinary play.
All thirteen image checks, 23 tool tests, Python formatting/lint and inventory
checks pass. The inventory now has 139 reviewed source entries; its one known
extent conflict/gap is the automatic merger of SystemOut with the following
1012-byte debug routine at `80014af0`, not a newly discovered overlap. Provisional
inventory counts remain unsuitable as a completion denominator.
Next: blade (`80035c28..8003694c`) and unarmed (`8003694c..80037538`), then
wait/search/pursuit and the complete AI dispatcher. All other source/module,
compiler and whole-game validation boundaries remain in the active goal.

Heavy combat committed as `97e5962` (Codex). Blade combat
(`80035c28..8003694c`, 3,364 bytes) now matches, bringing coverage to
134 C functions / 57,880 text bytes in ninety-four units. Its forced-input
path writes -1 before returning; state 8 alone leaves the diagnostic untouched.
The action range uses an unsigned subtraction without the heavy routine's
halfword truncation. A shared final return reproduces the short-value branch
scheduling without artificial state or register restrictions.

Blade retains held attack input on nondecision frames, separate long-range RNG
draws, diagnostic 204 even when terrain rejects a command, direct item priority
1/4/6/10/8 and 0xf1's attack override of a chosen item. Retreat clears only the
three offset coordinates and phase through the captured thinking pointer.
The existing item and command helpers continue to execute directly.

The fixture adds 1,443 owned blade cases; the complete 5,273-case owned combat
suite passes. All 40,000 saved JP blade records pass, along with the 90,000
affected fighter/home/flank records replayed again. The fixture now supports
264,000 distinct saved combat/tactics records including previously verified
heavy/ranged/dog records. Action/voice requests retain supplied boundaries;
these are instruction records, not ordinary-play evidence. Unarmed remains
original code, as does chase in this image despite its separately verified draft.
All thirteen image checks, 23 tool tests and Python formatting/lint pass.
Next: unarmed (`8003694c..80037538`), wait/search/pursuit and the full AI
dispatcher, then all remaining game/image/module and whole-game boundaries.
The complete-game goal remains active.

Blade recovery committed as `b9f34f2` (Codex). Unarmed combat
(`8003694c..80037538`, 3,052 bytes) now matches, bringing coverage to
135 C functions / 60,932 text bytes in ninety-five units. All six weapon
program table entries now resolve to matching C, including repeated heavy/blade
entries and the unarmed-owned dog delegation. This closes that table's source
boundary, not the AI subsystem or whole game.

Unarmed preserves dog/forced/state gate order, short frame remainders, 2500/1000
combo limits, initial +/-500 steering, the 300 close-attack facing threshold,
extra jump-command chance between decision frames and 0xe9's directional attacks.
Retreat clears phase while retaining chase offsets, and beyond 5000 overwrites
input with forward movement even after an item has been selected. The inline
mid-angle guard chance allows the compiler to merge its tail while retaining the
original subsequent thinking-pointer reload; no artificial reload is inserted.

The fixture passes 1,361 new unarmed cases and the full 6,634 owned combat suite.
All 40,000 saved JP unarmed records pass, as do 130,000 affected fighter/home/
flank/dog-caller records replayed through the new source. The shared fixture now
supports 304,000 distinct saved combat/tactics records, with supplied action/voice
boundaries and direct RNG, steering, chase, commands, combo and item helpers.
These are instruction checks, not ordinary-play evidence. The chase source draft
still has separate compiler differences and does not replace original image code.
All thirteen images, 23 tool tests and Python formatting/lint pass. Inventory
reconciliation records 141 reviewed entries (135 C plus six assembly); the existing
SystemOut/debug-routine extent conflict remains unchanged.
Next: wait/search/pursuit (`800383fc`, `80038844`), then the full AI dispatcher.
The user reiterated prioritizing game/engine functions; SDK source recovery is
lower priority. All remaining images/modules, nonmatching compiler differences
and whole-game evidence stay in the active complete-game goal.

Unarmed combat committed as `8039314` (Codex). Waiting and pursuit now match
all 2,804 bytes at `800383fc..80038ef0`, bringing coverage to 137 C functions /
63,736 text bytes in ninety-seven units. Waiting's internal cleanup address
`800387fc` remains part of that routine, not a separate function entry.
The original compiler merges shared return/cleanup paths and detour counters;
readable labels and ordinary scalar assignments reproduce this without fixed
registers or artificial stack content.

Waiting preserves signed-halfword flag truncation, special actor alerts,
post-increment alignment timeout and byte turn counters. Pursuit retains full
flag width on recognition, signed horizontal arithmetic, X-before-Z terrain
traversals, short detour distances and separate actor/global position pointers.
Successful detours preserve destination padding; both failures copy the full
actor position VECTOR. Arrival resets then increments its timer, and switching
from looking to waiting still runs that tick's look logic. Division by zero at
all six search-turn sites remains unchanged.

All 1,272 owned search cases pass (739 waiting, 533 pursuit), as do all 41,400
existing JP search records across 23 maps. The shared SDK normalization hook
and MCD loader are reused; private replay executes terrain, steering and RNG
with the saved oracle's supplied action boundary. These checks are not ordinary
play. Terrain traversal still uses original code in the matching image; its
separately verified C draft remains nonmatching.
All thirteen image checks, 23 tool tests, Python formatting/lint and inventory
reconciliation pass. The inventory has 143 reviewed entries; the preexisting
SystemOut/debug-routine extent conflict is unchanged. Next: complete AI dispatcher
`8002fce4..80031574` and its existing behavior/runtime records, while keeping the
user's game/engine priority. Remaining source drafts, every other executable/
module and whole-game evidence remain in the active goal.


Search recovery committed as `e8fe0d4` (Codex). The full main AI dispatcher
`UpdateCurrentActorInput` (`8002fce4..80031574`, 6,288 bytes) now matches every
instruction, bringing coverage to 138 C functions / 70,024 text bytes in
ninety-eight units. Local pointer scopes, explicit early pad updates, signed
phase switching and the original shared recognition tails reproduce the compiler
output without artificial stack content or register constraints. This is a full
function, including its entry gates, phase dispatch and final input processing.

The recovered layout names rear/left/right terrain materials and rear height;
save-state byte `7e8` is the wrapping detection count. The return type is a signed
short, as the original sign-extended ABI requires. Radar/spotter globals are named;
two reset globals at `8008e848/84c` retain address-based names pending wider use
review. Player-distance and surroundings-sampling helpers remain original code.

All 257 focused complete-function cases pass, covering signed forced counters,
alert wrap and notice validity, flags left uncommitted on early exits, terrain
materials/water, jump thresholds and held-button edges, state-4 input overrides,
script/type gates, detection wrap, special-actor target cadence and the unchanged
difficulty -1 division trap. All 50,000 saved entry records pass (40,322 full
returns and 9,678 stops at perception dispatch), as do all 48,000 persistent
behavior fragment steps. Both previously excluded status fragments now pass
10,000 records each. The four full status helpers retain their existing fixture.

All 12,000 saved multi-actor runtime steps pass, totaling 48,000 complete AI
updates over four actors and five maps. These execute actual perception, targeting,
corpse notices, terrain, idle/combat/search programs, RNG, commands and pad history.
Existing controller/action/voice boundaries and controlled movement/posture inputs
remain supplied exactly as in the prior oracle; the shared SDK normalization hook
and MCD loader are reused. Some helpers still execute original assembly because
their C drafts are nonmatching. This validates the complete AI call under those
boundaries, not ordinary play, presentation, the full actor tick or the whole game.

All thirteen images, 23 tool tests and Python formatting/lint pass. The primary
inventory records 144 reviewed entries; its existing SystemOut/debug extent
conflict remains. A separate inventory including the broader Ghidra export adds
unreviewed proposals (especially SDK/internal labels); it is not a verified
function total and does not replace the primary count.

Next: recover `GetActorPlayerDistance` (`8003280c`) and
`SampleActorSurroundings` (`8003a2ac`), then continue game/engine and remaining
nonmatching source. Every other image/module and whole-game validation boundary
remains in the active complete-game goal.


Full AI dispatch committed as `ef57331` (Codex). `GetActorPlayerDistance`
(`8003280c..800328c4`, 184 bytes) and `SampleActorSurroundings`
(`8003a2ac..8003a44c`, 416) now match, bringing coverage to 140 C functions /
70,624 text bytes in one hundred units. The thinking layout now exposes the
original four-element material/height arrays with named direction indices.
Existing consumers retain exactly the same compiled bytes; indexed sampler
access stays within real arrays rather than crossing separate scalar members.

Distance keeps horizontal-only 32767 rejection, wrapped subtraction/squares and
the original INT_MIN absolute-value behavior. Sampling alternates ahead/behind
on even ticks and left/right on odd ticks, narrows distance to a signed halfword,
uses the global position/rotation/thinking contexts, and queries positive offset
before negative offset. It retains the missing-height sentinel, subtracts 2000
with wrapping otherwise, records each query's material and leaves the other
pair untouched. Both functions compiled exactly without compiler scaffolding.

`check_actor_navigation.py` passes 726 owned distance and 336 owned sample cases,
including overflow, ABI, separate actor/global buffers, untouched fields and
ordered supplied query results. All 36,800 existing JP navigation records pass
across 23 maps: 13,800 complete sampling calls and 23,000 final-dispatcher
fragments. Private probing uses actual terrain, the original MCD resources and
the shared SDK hooks. The full input fixture also passes again after integrating
these sources: 257 owned cases, 50,000 entry records, 48,000 behavior steps,
48,000 complete actor AI updates and 20,000 status fragments. Supplied boundaries
and nonmatching helpers remain as previously documented; ordinary play is unproven.

All thirteen image checks, 23 tool tests and Python formatting/lint pass. The
primary inventory now records 146 reviewed entries; its existing extent conflict
and gap remain unchanged.

Next: the state table's normal (`800238a4`, 1,780 bytes) and ready
(`80023f98`, 2,984 bytes) controls and the existing 40,000 JP standing records.
The table entries and full extents are verified in GAME.EXE. Continue every
remaining game/engine/image/module and whole-game boundary in the active goal.


Navigation helpers committed as `ec58505` (Codex). The complete normal-state
controller (`800238a4..80023f98`, 1,780 bytes) and its 20-byte jump table now
match. Coverage is 141 C functions / 72,404 text bytes in 101 units, plus
336 C rodata bytes and six small-data bytes.

The source preserves command recognition before ordinary buttons, player-only
forward turn halving, full-width backward turn doubling, signed-short yaw
wrapping, temporary ledge-probe state and restoration only after failure,
footstep RNG/material/call order, attack/guard/crouch/jump/item/movement priority,
and the map-8 hidden trigger's truncating division and full-word secret write.
Shared turning tails and explicit signed turn promotion compile naturally with
the default profile; no register assignments or padding are added.

`check_actor_standing.py` reuses the saved standing oracle with its original
action, ledge and presentation boundaries. Status processing, command lookup,
motion velocity and RNG execute directly. All 20,000 JP normal-state records
pass every saved field, ordered call and RNG count/seed. The 549 owned checks
add turn/yaw extremes, button priority combinations, status return narrowing,
wrapped fall thresholds, signed actor height at the ledge boundary, untouched
actor/model fields and secret-trigger coordinate edges/full-word writes.
Recognized commands clear only history slot zero, retaining later entries.
The fixture can also replay ready records, but ready remains original assembly
and is not yet counted as recovered. No ordinary-play claim is made.

All thirteen image checks, 23 tool tests and Python formatting/lint pass.
Next: recover ready (`80023f98..80024b40`, 2,984 bytes), its guard/dash/carry
branches and the other 20,000 existing standing records, then remaining actor
controls and game/engine routines. The complete-game goal remains active.


Normal controls committed as `1d560d2` (Codex). Ready controls
(`80023f98..80024b40`, 2,984 bytes) and their 132-byte jump table now match.
Coverage is 142 C functions / 75,388 text bytes in 102 units, plus 468 C rodata
bytes and six small-data bytes. The ready entry shares status and fall gates
with normal, but always halves forward turns, falls back to jumping commands
while accepting only `0x910`, and has distinct guard/dash/carry behavior.

The source retains jump-induced motion changes before dash fallthrough checks,
armed-only dash attacks, early guard returns, carry loop stop/resume, the
player-target carry gate, ten ordered map-12 item drops and recovery, and the
kind/sequence weapon-draw cancellation. Its double-guard test reads the aligned
first history pair as one original word. The temporary short status/material
code and assignment-form command checks reproduce the original compiler's
promotion and branch behavior without exceptional flags or register scaffolding.

The command data at `80083410..80083500` is reviewed as three five-entry groups
(standing, crouching, jumping, each with a terminator; jumping has two unused
slots). `ActorCommandTables[3][5]` exposes their proven common base and the
ready fallback's `+0xa0` address. Existing command/normal sources stay exact.
The dust helper's position/velocity pointers and full-width mode are checked
against its original body; it remains an unrecovered supplied presentation call.

The expanded standing fixture passes all 40,000 existing JP records (20,000
normal, 20,000 ready) and 1,175 owned cases. Added checks cover ready turn
extremes, guarded input precedence/early returns, dash jump fallthrough and
effect order, negative carry loops/turns, hidden carry coordinate edges and all
ten target/item arguments, draw cancellation at sequence 93/94, and command
fallback consumption including rejected commands. Original status, command,
velocity, recovery and RNG logic executes; the prior presentation/ledge/action
boundaries remain supplied. No ordinary-play evidence is claimed.

All thirteen images remain exact; 23 tool tests and formatting/lint pass.
Next: `UpdateCurrentActorStatus` (`8001fd24..800200d4`) and crouching
(`80024b40..80025440`), followed by every remaining game/engine/module boundary.


Ready controls committed as `c7931c5` (Codex). The shared controller status
handler (`8001fd24..800200d4`, 944 bytes) now matches. Coverage is 143 C
functions / 76,332 text bytes in 103 units; rodata/small-data totals are unchanged.
The reviewed flag and return-code names distinguish burning, poison and confusion.

The code preserves the disabled-player-only bypass, burning priority, poison's
frame/loop/attack-state gate, RNG/skill comparison, signed-short health wrap,
death/statistics/music/voice/health-display order, and confusion's return-zero
path that still changes the requested action. Rumble, kind-specific status
clearing and death-action substitutions occur only when the requested action
changed. Existing action requests are not simplified into unconditional immunity.

The standing fixture adds 2,435 direct status cases with complete return/ABI,
field preservation, RNG and notification-argument checks. They include all 256
actor kinds, unchanged-action gates, signed health extremes, skill thresholds,
poison death notifications, disabled player versus disabled NPC, negative loops
in attack state, and both confusion outcomes. All 1,175 standing cases and all
40,000 saved JP standing/ready records pass again through the newly recovered
handler. Presentation, death-statistics notifications and action/ledge decisions
retain the existing oracle's supplied boundaries; these are not play recordings.

All thirteen image checks, 23 tool tests and Python formatting/lint pass.
Next: the complete crouch controller (`80024b40..80025440`, 2,304 bytes), its
existing private records, then jump/attack/item starters and other game/engine
functions. Every remaining image/module and ordinary-play boundary stays in the
active complete-game goal.


Controller status committed as `212c4da` (Codex). The complete crouch controller
(`80024b40..80025440`, 2,304 bytes) and its 132-byte jump table now match.
Coverage is 144 C functions / 78,636 text bytes in 104 units, plus 600 bytes
of C rodata and six small-data bytes. Existing command-table storage now exposes
the crouching group too. Wall-entry, carry, pickup-notification and vector-delta
callee bodies verify their pointer/integer prototypes; they remain original code.

The source retains the full-width blend-frame subtraction, inclusive 512-unit
loot cone, command bypass for a valid corpse outside that cone, per-character
stock locks with the item-15 exception, halved loot and byte inventory wrap,
and marking even an empty corpse searched. Rolls keep signed half-speed turns,
root commit/yaw reset, held-attack completion, full-width slope denominators and
division traps. Forward probing preserves signed dimensions, wrapped coordinates,
material checks using the current node even after a missing height, directional
input clearing and guard/carry/wall/item priority. Ordinary C with the default
compiler profile reproduces the complete routine without padding or fixed registers.

`check_actor_crouch.py` reuses `crouch-oracle.py` through the existing machine,
SDK math and MCD loader. All 20,700 private records pass across 23 maps: 13,800
crouch, 3,450 wall and 3,450 carry calls. The latter two remain original assembly
and are not yet counted as recovered. All 1,283 owned cases pass, including all
item slots and three stock banks, lock/quantity edges, blend and cone boundaries,
commands, signed turns/dimensions, slope limits and division-by-zero traps,
full-pointer wall returns, root/splash/attack order, untouched buffers and ABI.
The saved target/action/presentation boundaries remain supplied; terrain, wall,
carry, command, velocity and recovery logic executes directly in private replay.
These instruction checks do not establish ordinary play.

All thirteen image checks, 23 tool tests, Python formatting/lint and inventory
reconciliation pass. The primary inventory has 150 reviewed entries; its existing
extent conflict and gap remain. Next: recover wall entry (`800227d8`), carry
initiation (`80020150`) and the remaining game/engine action starters. Every
remaining image/module and whole-game validation boundary stays in the active goal.


Crouch controls committed as `995ca6d` (Codex). Four supporting game/engine
functions now match: carry initiation (`80020150`, 364 bytes), wall entry
(`800227d8`, 448), vector subtraction (`8002f5c4`, 64), and item notification
insertion (`80051bb0`, 156). Coverage is 148 C functions / 79,668 text bytes in
108 units, with unchanged rodata/small-data and handwritten-assembly totals.

Carry preserves player-only search, type/terrain/weapon restrictions, every
non-root model part's parent check, the death/loop/state gates and rumble-before-
linking order. Wall entry retains signed width-plus-margin and height, angle
restrictions, its shared static output probe and success without a new action
when already on a wall or crouch is not held. Its `8008e828 == -1` gate uses the
same storage previously named ActorPreviousRadarValue by AI; wider lifetime and
semantic review remains open. Vector subtraction leaves padding untouched and
allows its static result to alias either input. Notification insertion finds the
first negative slot, shifts three entries only when full, narrows the item and
sets sixty ticks. The following draw routine corroborates the timer field.

The crouch fixture now adds 312 carry, 441 wall, 100 vector and 40 notification
cases. These verify all byte-valued target kinds, parent omissions and signed
part counts, full return pointers, all sixteen wall directions, width overflow
(including the -32768 velocity-negation edge), signed coordinates/heights,
untouched buffers, aliasing, queue eviction and timer preservation. The existing
1,283 crouch cases still pass. All 20,700 saved JP crouch/wall/carry records pass
again through the recovered helpers, with the prior target/action/presentation
boundaries unchanged. Pickup insertion has its own direct execution checks;
private replay intentionally retains the original oracle's notification boundary.

All thirteen images, 23 tool tests, Python formatting/lint and inventory checks
pass. The inventory records 154 reviewed entries; prior extent conflict/gap
remain. Next: jump initiation (`80022de4`), attack/item initiation and remaining
actor controls. Every unrecovered game/engine function, other image/module and
ordinary-play boundary remains in the active complete-game goal.


Wall/carry/support helpers committed as `4ff1401` (Codex). Jump initiation
(`80022de4..80023010`, 556 bytes) now matches as readable C, bringing coverage
to 149 C functions / 80,224 text bytes in 109 units. No data totals changed.

The starter snapshots the requested action before committing the root, consumes
jumping commands even when rejecting their action, prioritizes command flip then
forward dash then directional input, and preserves signed-short selector replies.
Failed flip/dash jumps restore the request without a neutral fallback. Other
failed jumps attempt neutral motion, but a successful fallback can leave the
original requested direction and its velocity intact. Restoration suppresses
movement/effects only on the original failure path. Vertical velocity and speed
mode remain untouched; dash voices and water-flag splash retain their order.

`check_actor_start.py` reuses the existing motion module/header loader and saved
JP jump-entry records. All 15,240 records pass through real command lookup,
ChangeCurrentActorAction and motion selection, with the original root/tangent/
contact/audio boundaries supplied. Full actor/model/control/statistics state and
ordered calls agree between original and rebuilt images. The 530 owned checks
cover button priority, command consumption/rejection, short-return narrowing,
failed special jumps and ordinary fallback, previous-request equality, yaw and
signed-height extremes, sound/splash order, untouched fields and saved-register ABI.
These records are instruction evidence, not ordinary play.

All thirteen image checks, 23 tool tests, Python formatting/lint and inventory
checks pass. The inventory now has 155 reviewed entries with the existing
SystemOut/debug extent conflict and gap unchanged. Next: the complete attack
starter (`80023010..8002364c`) including its stealth branches, then item initiation
and further game/engine controls. The complete-game goal remains active across
all images/modules and unresolved validation boundaries.


Jump initiation committed as `838cbb3` (Codex). The complete attack starter
(`80023010..8002364c`, 1,596 bytes) is recovered in
`nonmatching/game.exe/actor_attack_start.c`. Its text size, frame, branches and
operation order agree; eight instruction operands still differ in the allocation
of A0/V1 during the stealth event-table lookup. No padding, fixed registers or
exceptional flags were added. It remains outside matching coverage, which stays
149 C functions / 80,224 text bytes in 109 units.

The source names all seven stealth variants and the four-byte event records,
three character banks, paired actions and saved origin. It preserves the early
weapon draw even after later rejection, strict directional thresholds, Tatsumaru
map/type restrictions, penalty decrement and event skip, all sixteen origin bytes,
wrapped story damage, attacker-registry search past terminators, victim equipment/
collision/motion/velocity/kill order and normal attack failure restoration.

`check_actor_attack_start.py` reuses the existing starter machine and motion
loader. All 30,480 JP attack-entry records pass; 93 retain the original saved
internal stop at `800232ac` and are explicitly distinguished from full returns.
The existing `stealth-oracle.py` supplies a separate 5,176 JP paired-stealth records;
all execute through return with real UpdateMotion and velocity and match every
saved field. Target search, root, equipment, collision and kill notification
boundaries remain supplied as in those original oracles. Full guarded buffers,
ordered calls and state at equipment/collision/selection/kill agree between the
retail routine and the independently compiled draft at spare RAM.

The 3,072 normal and 655 paired owned cases cover priority/failure behavior,
all byte-valued target kinds, all seven variants and three characters, directional
thresholds and narrowed replies, event/penalty gates, signed health/height/blend,
wrapped damage, draw-before-rejection and ignored registry terminators. They
check untouched fields, complete origin padding and saved-register ABI. These
are instruction fixtures, not ordinary-play evidence.

Next: item initiation/consumption and further actor controls, while keeping the
eight-instruction attack allocation boundary open. The complete-game goal remains
active across all remaining game/engine functions, images and modules.

All thirteen image checks, 23 tool tests and Python formatting/lint pass for this
increment. Matching coverage and the existing inventory boundaries are unchanged.


Attack/paired-stealth recovery committed as `7c772e8` (Codex). Item initiation
(`8002364c..800238a4`, 600 bytes) and item refund (`80051b78..80051bb0`, 56 bytes)
now match, including the starter's 84-byte dispatch table at `8001232c`.
Coverage is 151 C functions / 80,880 text bytes in 111 units, with 684 C rodata
bytes and six small-data bytes. Actor byte `1b` is now named `active_item`,
corroborated by consumption, dispatch, refund and the existing damage-item call.

The starter preserves the scripted non-grapple restriction, sound placement and
new-button gate, moving throw overlays without a new press, signed overlay replies,
and rereading selection after overlay success. Ordinary use consumes before
selecting an action, tests the full int consumption return, does not refund after
failed motion selection, and keeps the requested action/speed mode after failure.
Unsupported items restore their quantity; item 20 additionally sounds unavailable.
Refund separately restores selection, retains the active item, skips all high-bit
markers and increments any accepted byte index, including grapple, with wrap.

Consumption is recovered in `nonmatching/game.exe/item_consume.c`: 140 bytes
and the original frame, with five remaining byte-index truncation/register
instruction differences. It correctly retains grapple quantity, updates active
selection only on success and sounds empty only for the player. It is not counted
as matching C. Both consumption and refund retain the original unchecked indices
below 128; bounded fixtures reserve and inspect that entire span.

`check_actor_item_start.py` extends the existing starter machine and motion loader.
All 25,400 private JP records pass: 5,080 consumption and 20,320 item-entry calls.
The existing `item-entry-oracle.py` supplies the setup and saved fields. Actual
motion and overlay selection executes; tangent/contact/audio boundaries stay
supplied. The rebuilt fixture redirects only the original consume entry to the
independently linked draft, without changing the exact output image. Full guarded
actor/model/control/statistics buffers and ordered calls agree with retail.

The 3,072 inventory/refund and 1,764 starter cases cover all byte-valued selected/
active IDs, quantities and wrap, player-only feedback, full-width script flags,
button edges, every dispatch case, unsupported refunds, failed motion retention,
held/no-button overlays, narrowed overlay replies, full consumption replies and
selection mutation during overlay. Saved registers and untouched fields agree.
These instruction fixtures do not establish ordinary play.

Next: wall movement (`80025440`), further ledge/action controllers and remaining
engine routines. Attack's eight register differences and consumption's five
instruction differences remain open, alongside prior nonmatching drafts, all
unrecovered images/modules and whole-game validation in the active goal.

All thirteen image checks, 23 tool tests and Python formatting/lint pass. The
primary inventory records 519 provisional game entries, 157 reviewed, and 449
SDK entries; its existing SystemOut/debug extent conflict, gap and unresolved
call/pointer targets are unchanged. The broader Ghidra inventory is retained
separately and does not replace that provisional baseline.


Item recovery committed as `46df2ef` (Codex). The complete wall controller at
`80025440..80026100` now matches 3,264 text bytes and all three dispatch tables
at `800124ac..80012564` (184 bytes). Coverage is 152 C functions / 84,144 text
bytes in 112 units, with 868 C rodata bytes and six small-data bytes.

The controller preserves shared motion-key edits during alignment, signed angle
and blend arithmetic, the blocked-12/rounded-4096 exception, command and guarded
roll priority, slide direction and cached pre-probe facing. Failed probes roll
back using the current velocity; mismatched corners can clear input and then
release cover. Wall item selection consumes before checking allowed item/facing,
refunds directly (including grapple wrap), and retains sound/call order.
Throws use the signed two-thirds animation tick and dispatch all five item kinds.
Release retains short camera-mode interpretation, weapon-draw result narrowing,
velocity/yaw ordering and model reload after action selection.

`CameraMode` now has a reviewed partial enum declaration. T1's camera mode is
also an enum; in GCC 2.8.1 that type produces the retail camera-switch tree where
an integer switch differs. T2 values 9..12 are checked against its camera and
wall code, not copied from T1's differently numbered modes. Other mode values
remain unnamed. All existing units still match with this declaration.

`check_actor_wall.py` reuses the existing ABI machine, bounded GTE normal hook,
actor setup, motion loader and MCD loader. All 18,400 saved JP wall records pass
across 23 maps with actual terrain, command, inventory, motion and recovery code.
The original oracle's root publication, audio, item spawn and spline-tangent
boundaries remain supplied. Full actor/model/control buffers, shared starting
clip keys, call order and saved-register ABI agree between retail and rebuilt C.

Another 4,267 owned cases pass: 556 alignment/command, 725 sliding, 1,577 item,
504 throw and 905 release cases. These include signed extrema, probe-side
velocity/yaw mutation, unsupported byte indices, grapple quantity wrap, camera
word-versus-halfword gates, full consumption replies, narrowed draw replies and
model replacement during selection. These are instruction fixtures; ordinary
play and complete-game validation remain open.

All thirteen image checks, 23 tool tests and Python formatting/lint pass (65
Python files). The primary inventory remains 519 provisional game entries,
now 158 reviewed, and 449 SDK entries; its known extent conflict, gap and
unresolved call/pointer boundaries are unchanged. Next: the remaining game-side
jump, item and attack controllers around `800280cc..8002a450`, then remaining engine
routines and the recorded nonmatching boundaries. The complete goal stays active.


Wall recovery committed as `72b6189` (Codex). The complete jump controller at
`800280cc..80028704` now matches all 1,592 text bytes, including its 48-byte
frame and saved registers. Coverage is 153 C functions / 85,736 text bytes in
113 units; C rodata remains 868 bytes and small data six bytes.

The implementation preserves positive-loop/landed precedence over ceiling
handling, flip yaw on the landing path, signed-height landing selection, and
the arithmetic-right-shift apex calculation versus truncating division in the
flip check. Negative blend frames undo horizontal motion with 32-bit wrap.
Air steering retains down/right precedence, halfword addition before its joint
X/Z limit, and the original motion-dependent vertical acceleration.

A new jump edge during descent attempts a wall kick before attack/steering;
even a blocked-zero or rejected attempt suppresses those alternatives. The
probe uses signed half-height and wrapped signed width, forces the low terrain
options halfword to one then zero, and only treats selector reply -1 as failure.
Voice and rumble precede rereading the wall direction and current velocity.
The uneven-ground tail rereads actor state after those calls, retains X-before-Z
short-circuit division and the retail divide-by-zero traps, and stops only X/Z.

`check_actor_jump.py` reuses the ABI machine, bounded normal GTE, actor setup and
MCD loader. All 13,800 saved JP jump records pass across 23 maps with real
terrain and movement instructions. Action selection, attack, voice and rumble
retain the existing `jump-oracle.py` boundaries. All saved fields, complete
actor/model/control buffers, call ordering and returning ABI agree with retail.

The owned suite adds 1,775 cases: 652 motion/landing, 810 steering, 204 kick and
109 slope cases. Twelve slope cases intentionally stop at the original zero-
divisor instruction; only returning cases claim saved-register restoration.
The suite covers signed limits, action-versus-motion selection, opposing inputs,
wrapped positions/velocity, selection reply width, option halfword preservation,
callback-side wall/velocity mutation and post-attack terrain queries. These remain
instruction fixtures, not ordinary-play or complete-game evidence.

All thirteen image checks, 23 tool tests and formatting/lint of 66 Python files
pass. The primary inventory remains 519 provisional game entries, now 159 reviewed,
and 449 SDK entries, with the same extent/gap/unresolved-target boundaries.
Next: the `80028704` transition controller, item controls and remaining attack
logic, then the outstanding engine/source drafts and all other images/modules.
The complete goal remains active.


Jump recovery committed as `ab2f2e4` (Codex). The complete transition controller
at `80028704..800290d4` now matches 2,512 text bytes and its 64-byte dispatch table
at `8001268c`. Its floor-alignment helper at `8002d354..8002d4f8` also matches all
420 bytes. Coverage is 155 C functions / 88,668 text bytes in 115 units, with
932 C rodata bytes and six small-data bytes. The original 48/40-byte frames and
saved registers match under the default compiler profile.

Transitions preserve module-defined weapon-change frames, the exact -1 table
sentinel, signed one-third duration fallback and weapon-name-dependent voice.
Falling retains halfword drag, signed actor height, kind/loop hard-landing gates,
health/velocity/difficulty reloads after floor alignment, wrapped health subtraction,
health-display order, RNG selection and animation blend frames after failed
selection. Landing retains blocked displacement, X/Y reset with Z drag, rumble
before the dry/wet and animation-frame rechecks, full-word camera reset and the
new-button flip override. Recovery uses the requested action for voices, keeps
positive-loop priority, and assigns spit collision ownership after spawning.

The floor helper checks material and uneven-ground flags, samples both sides of
the posed root using surface heights, reloads root coordinates across queries,
and preserves front-before-back pitch limits. Both successful queries cause root
publication even when neither pitch branch changes the rotation.

The shared input declaration is now signed short, corroborated by T1's dtPAD
and the JP bare-input load at 80028e70. The dispatcher explicitly converts to
unsigned short for its logical item-selector shift. All existing C units still
match. The reviewed item-object prefix exposes its model part and collision
index; projectile creation itself remains retail and is not counted as C.

`check_actor_transitions.py` reuses the ABI machine, bounded normal GTE, actor
setup, motion-module loader and MCD relocation. All 23,000 saved JP special
records pass across 23 maps: 18,400 controller calls and 4,600 floor calls.
Terrain, movement, RNG, motion selection and recovery execute directly; audio,
root publication, equipment, attack and projectile creation retain the existing
oracle's supplied boundaries. Full guarded actor/model/control buffers, collision
owners, ordered calls, terrain state and saved-register ABI agree with retail.

Another 1,385 owned cases pass: 437 weapon timing, 180 falling, 340 landing,
307 recovery/spit and 121 floor alignment cases. They exercise arithmetic limits,
table duplicates and sentinels, negative loops, callback mutations, word-versus-
halfword camera checks, failed selection, signed collision indices and query
ordering. These remain instruction fixtures, not ordinary-play evidence.

All thirteen images, 23 tool tests and formatting/lint of 67 Python files pass.
The primary inventory remains 519 provisional game entries, now 161 reviewed,
and 449 SDK entries; the known extent conflict, gap, 37 call targets and 329 data
pointer targets remain open. Next: the 4,988-byte item controller at 800290d4,
then attack control and remaining game/engine source boundaries. All other
images/modules, nonmatching drafts and whole-game validation remain in the
active complete-game goal.

Transition/floor recovery committed as `3a12f04` (Codex). The complete item
controller at `800290d4..8002a450` now matches 4,988 text bytes and the 60-byte
dispatch table at `800126cc`. Three medicine helpers at `800559ec..80055a7c`
add 144 matching bytes. Coverage is 159 C functions / 93,800 text bytes in
117 units, plus 992 C rodata bytes and six small-data bytes. The original
56-byte controller frame and all saved registers match the default compiler
profile without padding, register pinning or exceptional flags.

The controller preserves held aiming and cancellation, signed frame/duration
arithmetic, NPC versus player direction construction, one-sided yaw limiting,
full-word camera modes, shuriken RNG before the difficulty check, and the
map-18 rice trigger. Cancellation uses the requested action and directly
increments the selected inventory byte, including grapple and out-of-range
indices. Grapple failure/flight/attachment keep their early returns and
callback-side reloads. Release uses wrapped abs, signed halving, the existing
velocity initializer including its pad, and a signed actor-height quarter on
attachment. The original SDK square root returns 999 for 1,000,000; this yields
grapple pitch 511, not an idealized 512. Fire-arrow forward direction explicitly
clears its pad while other paths preserve the original copied/uninitialized pad.

Medicine preserves short healing wrap before signed maximum clamping. Antidote
clears poison before healing. The adjacent breath-restoration helper remains
retail. Item/effect constructor names and grapple queries are reviewed bindings,
not additional recovered bodies. `CameraAimYaw` at `8008ebce` is corroborated by
the camera rotation callers; the older private oracle's `pitch` key is retained
only for compatibility with its saved records.

`check_actor_item.py` reuses the saved-register ABI machine, bounded normal GTE,
actor setup and hash-checked motion loader. All 50,800 existing JP item-control
records pass across 127 actor kinds. Movement, normalization, RNG, medicine,
motion selection and recovery execute directly. Spawns, grapple queries and
presentation retain the existing oracle's supplied boundaries. Every saved
field, complete guarded actor/model/control buffer, inventory byte, call trace,
math/RNG trace and returning ABI agrees between original and rebuilt code.

Another 2,564 owned cases pass: 621 medicine, 1,021 timed uses, 620 aim/cancel,
46 aiming/release, 103 grapple and 153 other action cases. They cover signed
limits, camera width, all 256 selected-item bytes, quantity wrapping, direction
padding, first-frame priority, callback mutation, failed action selection and
the teleport path's two separate recovery calls. These are instruction fixtures,
not ordinary-play or complete-game evidence.

All thirteen image checks, 23 tool tests and formatting/lint of 68 Python files
pass. The primary inventory remains 519 provisional game entries, now 165
reviewed, and 449 SDK entries. The extent conflict, gap, 37 call targets and
329 data pointer targets remain open. Next: swimming at `800265e4`, attack at
`8002a450` and its adjoining routines, with boundary review before adopting the
disassembler's merged spans; then remaining game/engine source boundaries.
Nonmatching drafts, other images/modules and whole-game validation remain in
the active complete-game goal.


Item recovery committed as `1b5f5ef` (Codex). The complete swimming controller
at `800265e4..800280cc` now matches 6,888 text bytes and its 224-byte dispatch
table at `800125ac`. `RestoreActorBreath` at `80055a7c` adds 16 exact bytes to
the medicine unit. Coverage is 161 C functions / 100,704 text bytes in 118 units,
plus 1,216 C rodata bytes and six small-data bytes. The original 80-byte frame
and saved registers match under the default compiler profile.

Swimming preserves the separate surface and dive corner queries, query order,
material/null handling, signed escape-mask indexing, narrowed displacement and
wrapped position updates. Surface and dive masks accumulate rather than replace
one another. Both bank samples execute before deciding to climb; bank eligibility
precedes jump-to-dive, which precedes release/turning. The table at `8008355c`
is a distinct four-entry object despite containing the same corners as the terrain
probe table at `800835dc`; neither table is substituted for the other.

Underwater steering processes each directional bit independently and tests pitch
limits after preceding updates. Negative kick loops decrement with signed short
wrap, then scan all seven history entries for jump bits. Crouch+jump can override
the kick-history request. Surface steering instead gives right priority when both
horizontal directions are held. Division by two/three truncates toward zero.
The water leap sets action `0x606` but retains the requested speed mode; even a failed
motion change is followed by frame 5, forward speed 150 and both voices.

Grapple launch/flight keeps full-width status, signed one-sided aim limits,
vector padding, root orientation and the early returns that bypass common splash
logic. Breathing medicine decrements the item byte at frame 1 and restores breath
at half duration, with loop completion taking priority. Tube presentation checks
the requested action after showing it. Dive completion rereads posed position and
model height, copies the vector pad, then commits the root. The final splash can
coexist with a state-specific splash and retains signed game-clock modulo.

`check_actor_swimming.py` reuses the ABI machine, bounded GTE hook, actor setup,
hash-checked motion-module loader and MCD relocation. All 23,000 saved JP swimming
records pass across 23 maps. Terrain, SDK movement, RNG, medicine, motion selection
and recovery execute directly. Equipment, attack/jump requests, presentation,
posed-root/dimension replies and grapple queries retain the existing oracle's
supplied boundaries. Full guarded actor/model/control buffers, terrain state,
camera words, ordered calls, math/RNG traces and saved-register ABI agree.

The 4,686 owned cases pass: 603 border probes, 412 surface controls, 151 bank
checks, 2,858 underwater cases, 81 grapple cases, 203 transitions and 378 breath
cases. They cover arithmetic limits, unchecked mask indices, all kick-history
patterns, input priority, opposing directions, callback mutation, failed selection
and independent/common splash ordering. These are instruction fixtures, not
ordinary-play or complete-game evidence.

All thirteen images, 23 tool tests and formatting/lint of 69 Python files pass.
The primary inventory remains 519 provisional game entries, now 167 reviewed,
and 449 SDK entries; the extent conflict, gap, 37 call targets and 329 pointer
targets remain open. Next: the attack controller at `8002a450..8002ba28` (5,592
bytes), then its neighboring controllers at `8002ba28` and `8002c394` and remaining
game/engine source boundaries. The private function table and disassembled return
at `8002ba20` agree on that attack extent. Outstanding nonmatching drafts, other
images/modules and whole-game validation remain in the active complete-game goal.


Swimming recovery committed as `dbb38d0` (Codex). The complete attack controller
at `8002a450..8002ba28` is now readable in
`nonmatching/game.exe/actor_attack.c`. Its 5,592-byte retail extent and 92-byte
dispatch table are reviewed. The draft is not counted as matching C: default
compilation produces 5,584 bytes and a 96-byte frame, versus retail's 88-byte
frame. The compiler hoists the collision-disable mask into a saved register and
spills the weapon pointer captured at entry. It also folds the initial signed
stealth-action comparisons into an unsigned range test. Remaining register allocation and
associated instruction/table-address differences need resolution. No special
flags, padding or fixed-register declarations are used.

`GetHorizontalDistance` at `8002f428..8002f4ac` matches 132 bytes. It preserves
wrapped X/Z subtraction, the per-axis abs threshold and the SDK square root.
The threshold does not cap the returned diagonal distance: `(32766,32766)` yields
46152. INT_MIN's wrapped abs passes the signed threshold; its squared low word
can be zero. The SDK returns 999 for a length of 1000. Y and the vector pads are
unused and unchanged. Matching coverage is now 162 functions / 100,836 text bytes
in 119 units; C rodata remains 1,216 bytes and small data six bytes.

Attack recovery includes animation-driven grip changes, nocking/arrows/guns,
kunai fans, map/kind fire-arrow selection, directional combos, landing/death,
knockback drag, target steering, poison interruptions, paired stealth aborts and
completion, weapon clashes, trail start/stop and action-change root correction.
AttackDefinition's motion, steering and contact/trail frame fields are now named
without changing its layout. The cached weapon and attack pointers, callback
reloads, signed narrowing, unchecked trail slots and overlapping frame priority
remain visible in the source. Projectile/effect bindings are reviewed callers,
not recovered constructor bodies.

`check_actor_attack.py` reuses the ABI machine, actor setup, motion loader and
existing JP records. All 72,744 saved records pass: 29,400 combat updates, 30,744
sequence steps and 12,600 paired-stealth updates. Combat records retain the old
oracle's supplied next-action/sequence bypass; sequence records retain its stop
before common completion logic. Stealth records run through return. The fixture
resumes the epilogue after sequence snapshots so saved registers and the stack
are still checked. Motion selection, status, contact handling, collision iteration,
RNG and SDK math execute directly where the old oracles did so. Presentation,
posed roots, projectile constructors and the other supplied boundaries remain
explicit. Standalone draft linking now supports a bounded rodata reservation for
the controller's actual switch table.

Another 1,309 owned controller cases pass: 720 sequence/combo/loop, 141
contact/steering/status and 448 stealth cases. Eighteen horizontal-distance cases
check arithmetic edges and input preservation through the matching helper.
They verify opposite-direction priority, combo-window boundaries, frame-specific
projectiles, map/kind/RNG fire-arrow gates, kunai callback reloads, attack-table
index wrapping, negative-loop wrap, clash flag equality and signed midpoint overflow,
voice-before-position reloads, post-spark owner reloads, trails after a clash,
unbounded fifth-trail writes, entry-cached weapon identity, full-width status
replies, failed stealth motion changes, copied origin pads and signed duration
thresholds. They are instruction fixtures, not ordinary-play validation.

All thirteen image checks, 23 tool tests and formatting/lint of 70 Python files
pass. Inventory remains 519 provisional game entries, now 168 reviewed, plus
449 SDK entries. The extent conflict, gap, 37 call targets and 329 data pointer
targets remain open. Next: neighboring controllers and remaining game/engine
source, while retaining the attack draft's matching boundary. Other executables,
modules, nonmatching work and whole-game validation remain in the active goal.


Attack/distance recovery committed as `3011ac3` (Codex). Hurt playback is now
readable in `nonmatching/game.exe/actor_hurt.c`, covering the complete
`8002ba28..8002c394` controller. Its 2,412-byte text extent, 40-byte frame and
152-byte switch table at `8001276c` are verified. The default compiler reproduces
the table exactly and every instruction except the order of the independent
shifts at `8002c130` and `8002c134`. Retail shifts the decremented loop first,
then the delay; C emits those two instructions in reverse order. The source stays
outside matching coverage. No assembly patching, padding, register pinning or
exceptional compiler profile is used.

Hurt playback is distinct from the already matched incoming-damage resolver at
`800202bc`. It retains unclamped four-unit recoil decay, right-priority half-speed
turning with truncating division, first-frame status voices and burning removal,
signed sleep-loop underflow, airborne knockback and immediate landing selection.
The vertical knockback formula uses arithmetic right shift of clip duration,
while the downed recovery delay uses truncating division of health loss. The
requested action chooses knockback direction and landing motion, even when it
differs from the playing motion. A missing-floor request can therefore change
which landing motion is selected in the same update.

The airborne blood check runs after motion selection, rereads its frame and is
suppressed on map 12. The posed-point query precedes the random angle. Landing
rumble, difficulty alert, terrain-material effects and voice retain their order
and callback reloads. Surface ripples consume RNG in the original X/Z/splash
order and retain wrapped coordinates; underwater hurt uses particle mode 2.
Downed actors with negative frames return before the death test. First-frame
player death can hide the held item twice. The handoff equips mode 3, aligns to
the floor, writes state 11 and loop 1, then calls the still-unrecovered death
controller. Nonhuman kinds at and above `0xe0` bypass the recovery wait.

`tools/check_actor_hurt.py` reuses the saved JP hurt oracle, ABI machine, actor
initialization and hash-checked motion loader. All 50,800 records pass across
127 actor kinds. Movement, RNG, motion selection and recovery execute directly;
root commitment, spline updates, posed-point replies, voices/effects, rumble,
alerts, equipment, floor alignment and death keep the prior supplied boundaries.
Full guarded actor/model/control buffers, ordered call/RNG traces, saved record
fields and returning stack/saved-register ABI agree between retail and the draft.

Another 3,215 owned cases pass: 597 recoil/turn/default-action, 44 sleep/status,
980 downed/death-handoff, 579 knockback, 1,008 water/landing and seven callback
cases. They cover signed arithmetic extremes, negative durations, small-speed
oscillation, opposing inputs, short timer wrap, strict landing and wait
thresholds, requested/playing action disagreement, material and frame priority,
RNG order, coordinate overflow and mutation across external calls. They do not
establish ordinary play, death-controller behavior or complete-game equivalence.

All thirteen images remain byte-exact. The 23 tool tests and formatting/lint of
71 Python files pass. Matching totals remain 162 C functions / 100,836 text bytes
in 119 units, plus 1,216 rodata bytes and six small-data bytes; six handwritten
functions / 8,164 bytes remain separate. Inventory remains 519 provisional game
entries (168 reviewed) and 449 SDK entries, with the extent conflict, gap,
37 call targets and 329 pointer targets still open. Next: recover the adjacent
4,032-byte death controller and preserve the two-instruction hurt matching task.


Hurt recovery was committed as `dbb975e` (Codex). The adjacent death controller
now matches all 4,032 text bytes and 92 switch-table bytes, with the original
64-byte frame and default flags. The 92-byte corpse blood-pool wrapper also
matches. Total recovery is 164 C functions / 104,960 text bytes in 121 units,
plus 1,308 rodata bytes and six small-data bytes. Six reviewed handwritten
functions / 8,164 bytes remain separate.

Death playback preserves carry-request priority over the frozen-loop sentinel,
player joint placement, signed half-width offset, turn threshold without snapping,
movement-dependent loop freezing, target/height/obstruction release and negative
yaw remainder. Dropping still sets frame -10 after failed motion selection and
copies the first rotation key into the entry-cached model while retaining its
collision-index pad. Frozen drowning corpses sink or emit clock-gated splashes.
Active drowning retains four shoreline probes, material filtering, full-width
escape displacement, signed pitch adjustment and original effect RNG order.

Stealth victims retain abort conditions, the B14 height exception, loop completion
before event dispatch and one event per update. Blood caches its angle between
voice and posed-point calls; sound rereads the event parameter before rumble.
Weapon events switch only CurrentActor to the player, restoring it afterward.
Event advancement reloads the current pointer after callbacks. Ordinary death
cleanup preserves first-frame priority, requested-action/map blood-pool gates,
entry-cached model parts, signed body resizing, contacts, alignment and focus reset.

`tools/check_actor_death.py` passes all 27,600 existing JP records across 23 maps,
plus 1,332 owned cases: 216 carrying, 177 frozen corpse, 200 drowning, 560 cleanup
and pool-wrapper, 171 stealth and eight callback cases. It uses the existing
instruction/oracle infrastructure. Terrain, motion selection, movement and RNG
execute directly in private replay; presentation, posed points, equipment,
floor alignment, spline and collision setup retain the prior supplied boundaries.
Owned wrapper cases execute the real wrapper with the final pool constructor
supplied. Full guarded state, ordered traces and returning ABI agree. These
checks do not establish ordinary play or complete-game equivalence.

All thirteen image builds, 23 tool tests and formatting/lint of 72 Python files
pass. The function inventory remains provisional: 519 game entries, now 170
reviewed, and 449 SDK entries; the extent conflict, gap, 37 call targets and 329
data pointer targets remain open. Next: the nearby water-effect helper and
remaining game/engine code, alongside the hurt/attack and older nonmatching
boundaries. The whole-game and remaining-image goal stays active.


Death/corpse recovery was committed as `6b3ca42` (Codex). The nearby actor
water-effect dispatcher now matches 560 text bytes and 24 table bytes at
`8002d63c` / `80012864`. It snapshots X/Z and either the water surface or the
actor's terrain floor (only when water depth is -1), dispatches six short modes,
and retains unsupported-mode no-op behavior. Modes 0/1 play voice 28, emit a
splash, then reread actor/player/motion for the alert gate. Modes 2/3 emit a
random-speed ripple, with voice 26 only in mode 2. Mode 4 emits a splash, may
recurse into mode 3, then plays voice 25. Mode 5 copies the full posed joint-2
VECTOR into mode-2 particles with null velocity, then plays voice 27.

Constructor review corrects the earlier `SpawnWaterRipple` binding: `8004518c`
is the splash/spray composite and is now `SpawnWaterSplash`; `80044f98` is the
single expanding ripple. Existing attack/hurt/death calls retain their addresses.
Historical oracle event labels remain unchanged. Neither constructor body is
counted as recovered source in this increment.

The 126 owned water-effect cases pass, including signed mode truncation, floor
selection, alert timing, recursive RNG and position resampling, current-actor
reloads and VECTOR pad behavior. Voices, point queries, alert setup and effect
constructors are explicit supplied boundaries. Existing death, hurt and attack
fixtures retain their older helper boundary and also pass their owned cases.
No ordinary-play claim follows from these instruction checks.

All thirteen image builds, 23 tool tests and formatting/lint of 73 Python files
pass. Matching totals are 165 C functions / 105,520 text bytes in 122 units,
1,332 rodata bytes and six small-data bytes; handwritten coverage stays separate.
Inventory is 519 provisional game entries (171 reviewed) plus 449 SDK entries,
with the same extent conflict, gap, 37 call targets and 329 pointer targets.
Next: terrain/collision initialization at `8002d86c` and remaining game/engine
code; the complete goal and older nonmatching work remain active.


Water-effect recovery was committed as `5769ff1` (Codex). Terrain initialization
at `8002d86c..8002d960` now matches 244 bytes with the original 280-byte frame
and default flags. The frame's 256-byte pathname buffer is used by the real
sprintf call. The source preserves the sequence-specific map2/map3 variants,
signed map argument, ordered avoidance/pool/count reset and negative-map return
without clearing the old terrain pointer. Nonzero cell-node offsets receive
wrapped base addition; signed negative cell counts skip relocation. Reusing a
buffer relocates it again rather than detecting an already-relocated resource.

The fixture executes actual SDK memset/sprintf and relocation with supplied file
acquisition. All 131 owned boundary cases pass, including high-word argument
poisoning, sequence boundaries, signed count limits, zero/overflowing offsets,
repeat initialization and mutation across acquisition/clear calls. All 26 MCD
files available under the JP stage directories also pass, totaling 2,173 cells.
Full guarded pool/map state, preserved query context, path arguments and return
ABI agree. This does not establish disc transport or ordinary play.

All thirteen image builds, 23 tool tests and formatting/lint of 74 Python files
pass. Matching recovery is 167 C functions / 105,948 text bytes in 124 units,
with 1,332 rodata and six small-data bytes; handwritten coverage is unchanged.
The provisional inventory has 519 game entries (172 reviewed) and 449 SDK entries,
with the same extent conflict, gap, 37 call targets and 329 pointer targets.
Next: revisit the adjacent height/probe/traversal matching boundaries, then
continue remaining game/engine source. The full executable/module goal remains active.


Terrain initialization was committed as `102de5b` (Codex). The adjacent height
query retains its original behavior-checked draft: making the per-node maximum
explicit removes the extra branch but grows the frame to 24 bytes, including
with an early continue. Expression-only forms retain the 20-byte excess or grow
further. These experiments were reverted; no compiler-only workaround is kept.
The model-part collision draft likewise retains its previous 236-byte form: a
named slot pointer, separate count increment and unsigned count variant do not
recover the missing register copy. Computing the slot before taking the old
count shrinks it further to 232 bytes. None changes matching coverage.

`GetHorizontalDistanceAndDirection` at `8002f50c..8002f5c4` now matches all
184 bytes under the default profile. It snapshots wrapped X/Z deltas, narrows
rotation to signed short, writes the folded direction, then applies the 32767
component saturation / SDK square-root path. This is a descriptive name; T1's
GetTargetDistance is only an algorithm reference with a different interface.

The geometry fixture adds 900 returning cases and 24 explicit SDK division-trap
cases, covering guarded source/output memory, aliased outputs, wrapped origins,
signed argument truncation, saturation and ABI preservation on return. With an
INT_MIN delta and the other axis zero, the existing ratan2 reaches BREAK 7 before
writing the output. The fixture stops at that instruction rather than repairing
this retail behavior. Other INT_MIN combinations can return through the wrapped
square path. Existing 345 length, 304 cosine, 336 movement and 345 direction
cases still pass. These are bounded instruction checks, not ordinary play.

All thirteen image builds remain exact. The 23 tool tests and formatting/lint of
74 Python files pass. Recovery is 167 C functions / 105,948 text bytes in 124
units, plus 1,332 rodata and six small-data bytes. Inventory is 519 provisional
game entries (173 reviewed), 449 SDK entries, and the unchanged extent conflict,
gap, 37 call and 329 pointer targets. Next: effect-pool allocation, registration
and removal, followed by remaining game/engine logic. Full-game and all-image
completion remains the goal.


Distance/direction recovery was committed as `0ee830a` (Codex). Four shared
effect-pool routines now match 376 bytes at `8003b264..8003b3dc`: reset, allocate,
register and remove. The 248-byte Effect header fields are now identified as
signed eviction priority and handler-table index; the weapon-trail constructor
uses the reviewed names without changing its output.

Reset marks 64 handlers as -1 and rebuilds all free pointers, leaving other
record bytes untouched. It clears the list head, resets the free cursor and
disables weather plus its post-update callback. Allocation uses only the first
62 free slots. At capacity it unlinks the first registered priority >= 4, calls
itself recursively and clears the selected record twice. Priorities below four,
including negative values, are protected. There is no empty/no-eligible guard.
Removal preserves the removed record and its stale next pointer, pushes it onto
the free-pointer stack and ignores missing/null/sentinel requests. Registration
appends and clears the new link without detecting duplicates; a repeated tail
creates a self-link, while an earlier record cuts off the reachable chain.

The new fixture checks six reset layouts, 139 lifecycle transitions, 15 exhaustion
cases and three duplicate registrations against complete guarded pool/list/
context state, call order and returning ABI. Three exhaustion cases stop at the
first null-record read; they do not pretend that path safely returns. Six real
weapon-trail create/finish/remove cycles exercise the recovered pool directly,
with real SDK memset and no supplied pool operations. The older 48 sampling,
240 decay and six quad cases also pass under their documented rendering/pool
boundaries. No ordinary-play or effect-renderer completion is claimed.

All thirteen builds remain exact. Recovery is 171 C functions / 106,324 text
bytes in 125 units, plus 1,332 rodata and six small-data bytes. The 23 tool tests
and Python checks pass. Inventory is 519 provisional game entries (177 reviewed),
449 SDK entries and the unchanged conflict/gap/37 call/329 pointer boundaries.
Next: water-effect construction and the remaining game/engine functions, keeping
all prior nonmatching boundaries and full executable/module recovery active.


Effect-pool recovery was committed as `03cb6dc` (Codex). Four further engine
functions now match 628 bytes with default flags: point-particle allocation
(`8003cb84`, 64), ripple allocation (`800447e8`, 64), ripple spawning
(`80044f98`, 112) and four-burst water spray (`80045008`, 388). Reviewed typed
payloads capture the twelve-point particle layout and the shared four-drop
surface layout used by blood, pools and ripple effects. Constructors register
priority/handler headers before callers fill the payload.

The ripple keeps the full input VECTOR including pad, signed 32-bit speed,
32-tick lifetime and flat plane. Spray constructs four sets of twelve points
with exactly 240 RNG draws; signed right shifts, halfword signs, wrapped Y
offset and full VECTOR copies are retained. The existing composite splash at
`8004518c` remains unrecovered, and neither particle updater is counted here.

All 263 owned construction cases pass: six descriptor constructors, 81 ripple
cases, 144 spray cases and 32 aliased-input cases. Checks cover fresh/near-full/
full pools, eviction, registration snapshots, complete guarded memory, RNG
values/order and ABI. Aliased input tests preserve allocation-before-sampling
and repeated input reads between spray bursts. The existing JP surface oracle
contributes 132 pure-ripple construction records, comparing its saved before-
update descriptors and seed. Rendering, updates and mixed-effect records stay
outside this increment; this is not ordinary-play evidence.

All thirteen image builds remain exact. Recovery is 175 C functions / 106,952
text bytes in 129 units, with 1,332 rodata and six small-data bytes. The 23 tool
tests and formatting/lint of 76 Python files pass. Inventory is 519 provisional
game entries (181 reviewed), 449 SDK entries and the unchanged open conflict,
gap, 37 call targets and 329 pointer targets. Next: composite splash construction
and remaining game/engine functions; all nonmatching and whole-goal work remains
active.


Water ripple/spray recovery was committed as `1989610` (Codex). Sprite-effect
allocation (`8003d6b8`, 80 bytes) and the composite water splash (`8004518c`,
752 bytes) now match under default flags. The sprite constructor initializes
count, parent and callback before registration. Splash creates an eight-sprite
ring, followed by four twelve-point sprays and four ripples. Its point lifetime
is 20, while the separate spray utility retains 32; ripple start ages are -15,
-19, -23 and -27. Sprite origin copies twelve bytes, point origin copies all
sixteen VECTOR bytes, and each ripple writes coordinates separately.

The random-particle initializer is shared without changing the existing spray's
388-byte output. Keeping size/lifetime setup at each call site avoids an extra
saved constant. The natural delay expression `i * -4 - 15` recovers the original
induction-variable setup order; no assembly or exceptional flags are used.

All 480 owned construction cases pass: nine constructors, 81 ripple, 144 spray,
198 splash and 48 aliased-source cases. They execute actual pool allocation,
registration, eviction, SDK memset, movement/trigonometry and RNG. Single-eligible
slot cases preserve the retail behavior where each new ripple evicts and clears
the point record before reading its offsets. Registration snapshots, entire
guarded pool/global/input state, events and ABI are checked. The existing private
JP surface oracle adds 284 construction records: 132 ripple-only, 126 splash-only
and 26 mixed. Saved descriptors and seed match; later particle updates, rendering
and ordinary play are outside this check. The ember motion callback is identified
and stored by the splash but remains unrecovered.

All thirteen builds remain exact. Recovery is 177 C functions / 107,784 text
bytes in 131 units, with 1,332 rodata and six small-data bytes. The 23 tool tests
and formatting/lint of 76 Python files pass. Inventory remains 519 provisional
game entries (183 reviewed), 449 SDK entries, one extent conflict, one gap,
37 call targets and 329 pointer targets. Next: effect updates and remaining
game/engine functions; all nonmatching drafts and whole-goal work remain active.


Composite splash recovery was committed as `0c6b94d` (Codex). Five further
engine functions now match 1,728 bytes under the default profile: point update/
draw (`8003ce44`, 780), rectangle allocation (`8003d150`, 64), rectangle update/
draw (`8003d344`, 580), origin transform setup (`8003d588`, 128), and rotated
transform setup (`8003d608`, 176).

Both particle updaters integrate all 48 halfwords, including SVECTOR padding,
then project four groups of three particles. Point drawing applies gravity
before signed depth/screen culling and submission; rectangle drawing submits
all three before gravity, leaving clipping to its packet routine. Age-negative
particles skip integration/presentation. Removal compares the pre-increment
signed age with lifetime, retaining the final update and halfword wrap. Color
clamps, signed blend, and rectangle width/height bit patterns are preserved.
The transform helpers clear an 88-byte ModelPart, set origin/parent and optional
three-axis rotation, run the original rotation update, then obtain/publish the
local-screen matrix. The input VECTOR/SVECTOR padding is not copied.

The natural pointer increments in the integration for-clause reproduce the
original load order. Moving them into the body changes register scheduling.
Attempts to share color/integration through inline helpers introduce a tile
pointer or change the loop-counter lifetime; those experiments were discarded.
The two distinct update routines retain straightforward scalar C and their
observably different projection/gravity/submission order.

`check_point_effects.py` passes three fresh/full-pool rectangle constructors,
48 transforms and 240 owned updates. It checks full guarded pool/global/input
state, registration, actual removal, preserved registers and payload snapshots
at projection/submission. SDK memset, rotation and clamp execute directly;
SDK matrix composition/projection and final packet submission remain explicit
boundaries, with controlled results exercising clipping and negative depths.
The original point renderer accepts a negative depth when it is nonzero and
below the signed limit; the fixture does not impose a new positive-depth gate.

Existing JP surface/sprite records supply 1,153 point-bearing cases, 4,395
initial descriptors and 70,425 particle updates. Only point descriptor evolution
is replayed, not the surrounding mixed-effect scenes. Surface records cover
4,033 point descriptors; sprite records contribute 362 rectangles. The sprite
oracle invokes the rectangle updater for both handlers, so its 327 size-less
point descriptors are deliberately excluded from this function-specific claim.
No rendering, whole-scene or ordinary-play completion is inferred.

All thirteen builds remain exact. Recovery is 182 C functions / 109,512 text
bytes in 135 units, with 1,332 rodata and six small-data bytes. The 23 tool tests
and formatting/lint of 77 Python files pass. Inventory remains 519 provisional
game entries (188 reviewed), 449 SDK entries, one extent conflict, one gap,
37 call targets and 329 pointer targets. Next: remaining particle setup and
sprite/surface handlers, alongside all earlier nonmatching game/engine work.
The complete executable/module recovery goal remains active.


Point-update/transform recovery was committed as `d0db993` (Codex). The weighted
point initializer (`8003cbc4`, 436), directed point initializer (`8003cd78`, 204)
and weighted rectangle initializer (`8003d190`, 436) now match with default
flags. The two weighted routines share one inline scalar implementation and
retain their distinct parameter-table addresses. Those tables remain in the
user's executable and are not added to source coverage.

Initialization copies the full origin VECTOR, then computes twelve velocities
from four control vectors and signed 32-bit weights. Products/additions retain
low-word arithmetic, signed right shift by four, and halfword narrowing before
the separate variable left shift that seeds each point. The directed wrapper
forms four X/Z spread corners, uses signed short spread for Y, ignores the
input direction's Y/pad, and invokes the point initializer with zero gravity.
Velocity/point padding and unrelated payload fields remain untouched. Aliased
controls are reread after each output store, including after the initial origin
copy; the directed wrapper instead snapshots its controls on the stack first.

`check_particle_bursts.py` passes 192 weighted and 120 directed cases with the
actual functions. It checks complete guarded pool/global/input/table memory and
ABI using both original tables and owned synthetic overflow/shift patterns.
Coverage includes original shift counts, low-five-bit masking for counts at/
beyond 32 or with bit 31 set, extreme coefficients/spread/gravity, input/output
aliasing and retained padding. No table bytes or generated fixtures are committed.

All thirteen builds remain exact. Recovery is 185 C functions / 110,588 text
bytes in 137 units, with 1,332 rodata and six small-data bytes. The 23 tool tests
and formatting/lint of 78 Python files pass. Inventory remains 519 provisional
game entries (191 reviewed), 449 SDK entries, one extent conflict, one gap,
37 call targets and 329 pointer targets. Next: sprite and surface handlers,
remaining game/engine functions and the recorded nonmatching controller/terrain
boundaries. All executable/module recovery remains part of the active goal.


Particle-burst recovery was committed as `4aa9284` (Codex). Sprite dispatch/
linear updates (`8003d708`, 1,088 bytes) and the ember callback (`8003e7c8`,
960 bytes) now match under default flags. Motion callbacks use an opaque payload
boundary with a typed SpriteEffect view inside each renderer. Separate channel
assignments retain the ember grayscale stores; a chained assignment omits one
register copy. No exceptional flags or assembly scheduling barriers are needed.

The dispatcher calls custom motion first, then checks the current last-particle
age for expiry. Linear motion increments all ages first only for positive
lifetime; otherwise it uses a 32-tick interpolation denominator with frozen ages.
It updates the shared frame descriptor's color before projection, advances the
frame clock only after a submitted sprite, then integrates origin and vertical
velocity. The ember path gates on old age but uses the incremented age, projects
with the old vertical offset, then retains the advanced offset. It expands X/Z
radially and switches from early expansion to lifetime interpolation. Both retain
signed remainder, halfword scale/frame/clock wrapping and depth-bias arithmetic.

Review corrected earlier SpriteEffect field names: `0xce` is vertical gravity,
`0xd0` is spin, as established by `8003dac4..8003dad8` and both rotation stores.
Water-splash stores are renamed without changing their order or bytes. Existing
private records label these fields the other way around; the new replay keeps
that historical serialization at its boundary. All 4,900 saved linear descriptors
have both fields zero, so the correction is additionally checked with independent
nonzero owned fixtures. No sibling repository is changed.

`check_sprite_effects.py` passes 492 returning and nine explicit division-trap
cases. Checks include whole guarded pool/global/descriptor state, shared images,
clamp/scale/rotation values, delayed/wrapped ages, signed lifetimes, empty counts,
clock/frame timing, callback mutation and actual removal. Invalid zero lifetime,
wrapped scale denominator or frame count stop at the retail BREAK 7 instruction,
with all prior writes checked; no recovery is fabricated. SDK memset, clamp and
rotation execute directly. ProjectModelPoint and final sprite submission remain
explicit presentation boundaries, matching the existing oracle's scope.

The existing JP oracles supply 806 sprite-bearing records / 5,388 descriptors /
40,651 updates. State comparison selects only linear/ember descriptors. For 203
sprite-oracle records whose sprite motions are entirely covered, all 15,689
submission descriptors also match. Mixed unsupported motions, actual projection,
GPU output and ordinary play remain outside this increment.

All thirteen builds remain exact. Recovery is 187 C functions / 112,636 text
bytes in 139 units, with 1,332 rodata and six small-data bytes. The 23 tool tests
and formatting/lint of 79 Python files pass. Inventory remains 519 provisional
game entries (193 reviewed), 449 SDK entries and the unchanged extent conflict,
gap, 37 call and 329 pointer targets. Next: remaining sprite/surface callbacks
and all outstanding game/engine and executable/module recovery.


Sprite-dispatch/ember recovery was committed as `a1f33f3` (Codex). Smoke motion
(`8003e480`, 840 bytes) and dust motion (`8003e260`, 544 bytes) now match under
the unchanged compiler profile. SpriteEffect explicitly names the shared storage
for frame durations and per-particle dust sizes without changing its layout or
existing callers' instructions.

Smoke uses half-rate signed grayscale fade, age-scaled X/Z spread and old Y for
projection before advancing the stored vertical offset. It advances the frame
clock before submission, while retaining the already selected image pointer;
linear/ember paths submit first. Dust selects frames[0] regardless of per-particle
frame, expands X/Z by one eighth per age, grows each particle's own signed size,
ignores depth bias and retains existing rotation and frame/clock state. Neither
callback integrates the emitter origin. Both retain the old-age gate, incremented
halfword age, wrapping arithmetic and signed division traps.

The extended sprite fixture passes 990 returning and 22 division-trap cases,
including full guarded state, shared-image mutation, direct callback calls,
unused frame indices, odd signed smoke fades, dust rotation retention and ABI.
Trap checks distinguish smoke's pre-submission frame-count failure from ember/
linear post-submission failure. Existing JP records supply 831 sprite-bearing
cases / 5,608 descriptors / 42,590 updates, plus all 17,796 submissions in 244
records containing only supported sprite motions. Other mixed motions contribute
only selected state. Projection and final GPU submission remain explicit boundary
hooks; these checks do not establish ordinary play or full rendering.

All thirteen builds remain byte-exact. Recovery is 189 C functions / 114,020 text
bytes in 141 units, plus 1,332 rodata and six small-data bytes. The 23 tool tests
and 79-file Python formatting/lint pass. Inventory is 519 provisional game entries
(195 reviewed), 449 SDK entries, one extent conflict, one gap, 37 call targets
and 329 pointer targets still open. Next: remaining sprite callbacks/constructors
and game/engine functions; earlier nonmatching work and full executable/module
recovery remain active.


Smoke/dust recovery was committed as `d62e756` (Codex). Three more sprite-motion
callbacks now match under default flags: healing (`8003f7dc`, 740 bytes), sleep
gas (`80045800`, 644), and dispersing smoke (`800467d0`, 964). Together with the
dispatcher, this covers the seven motion modes identified in the current PC/JP
sprite analysis; it does not establish that every effect callback is inventoried.

Healing computes a two-phase color pulse around signed lifetime/2, stores byte
wrap rather than clamping, keeps rotation unchanged, subtracts a fixed 16 from
projection depth and advances frames after drawing. A named integer color keeps
the full intermediate across the three channel stores and matches without extra
loads. Sleep gas preserves vertical offsets, rotation and frame/clock state;
it clamps the raw red value separately from raw-minus-eight for green/blue.
Dispersing smoke uses three different base colors with the same signed half-rate
fade, expands all three axes, advances animation before drawing, then integrates
the emitter origin even when no particle drew. It does not apply linear gravity.

The instruction fixture passes 1,737 returning cases and 42 division-trap cases
across seven modes. Saved surface/sprite/sleep-gas/powder records contribute 2,052
sprite-bearing cases / 21,388 descriptors / 174,540 updates. All 283,392 sprite
submissions in 1,721 records match, including mixed supported modes sharing image
descriptors. Full guarded state, intermediate snapshots, signed arithmetic,
retained fields, trap-stage writes, removals and ABI are checked. These are the
existing instruction-oracle records, not ordinary-play validation; projection and
GPU submission remain supplied boundaries.

All thirteen builds remain exact. Recovery is 192 C functions / 116,368 text
bytes in 144 units, plus 1,332 rodata and six small-data bytes. All 23 tool tests
and Python formatting/lint of 79 files pass. Inventory is 519 provisional game
entries (198 reviewed), 449 SDK entries and unchanged open extent/gap/37-call/
329-pointer boundaries. Next: sprite construction, surface effects and remaining
game/engine functions. The earlier nonmatching drafts and all executable/module
recovery remain active.


Healing/dispersing/sleep-gas recovery was committed as `597d583` (Codex).
Hit-spark construction (`8003eb88`, 236 bytes), burning-actor construction
(`8003f580`, 404) and a stationary four-image flame (`8003f714`, 200) now match
with default flags. The fourteen-byte bone-selection initializer at `80012a08`
is recovered as C-generated rodata. The build and isolated matcher now accept
exact byte lengths for rodata, retaining aligned starts, bounds/overlap checks
and instruction alignment. The following two original padding bytes remain raw.
No artificial array padding or compiler exceptions are added.

Hit sparks choose image/size only for impact 0/1. Other impact values still
allocate/register a one-particle record with a null frame; the constructor does
not add a fallback. Position copies sample twelve bytes after allocation and
parent clearing. Stationary flame size and lifetime narrow to halfwords, with
four consecutive image descriptors. Actor burning filters the original fourteen
bone indices against the signed model count on every iteration, retaining the
original index for paired delays even when bones are skipped. The packed interval
is unsigned low-half; duration is signed high-half. Each eligible bone gets a
parent coordinate, fixed size 1024, zero local origin and depth bias -16.

`check_sprite_spawns.py` reuses the existing guarded pool/construction fixture.
It passes 63 spark, 189 stationary-flame, 329 actor-burn and 34 alias cases.
Actual allocation/eviction/registration/memset execute, with registration snapshots,
whole pool/global/model/image/input state and ABI checked. Cases include missing/
negative bone counts, full pools and repeated single-slot eviction, extreme
packed values and allocation-overlapping positions. A model count stored in the
next free record becomes zero on allocation; the loop correctly creates only
its first eligible flame, proving the count is reread. Existing JP sprite/sleep-
gas/powder records add 156 supported construction cases / 176 calls / 1,082
descriptors, compared with their saved pre-update state and unchanged RNG seed.
No drawing or ordinary-play completion is inferred from construction checks.

All thirteen builds remain exact. Recovery is 195 C functions / 117,208 text
bytes in 147 units, 1,346 rodata and six small-data bytes. All 24 tool tests and
80-file Python formatting/lint pass. Inventory is 519 provisional game entries
(201 reviewed), 449 SDK entries, one extent conflict, one gap, 37 call targets
and 329 pointer targets still open. Next: remaining sprite constructors, surface
effects and all outstanding game/engine and executable/module recovery.


Combat spark/flame recovery was committed as `b8fb9b9` (Codex). Three more game
effect constructors now match under default flags: SpawnSmoke (`8003ddec`, 1,140
bytes), SpawnDispersingSmoke (`80046630`, 416) and SpawnSleepGas (`80045694`, 364).
SpawnSmoke replaces the earlier narrow SpawnLandingDust name; all five variants
are recovered, with dust-only weather gating and no allocation/input read for
unsupported variants. Its large-smoke branch uses the original movement helper,
spin two and staggered ages; the single-puff branches retain generic linear
motion. RNG use is 24/8/16/0/0 draws for the five supported variants.

Dispersing smoke narrows velocity components after copying position and always
initializes eight random offsets (24 draws), including its one-visible-particle
variant. Sleep gas uses no RNG, subtracts 128 from origin Y, and spreads eight
particles with two-tick delays. Its angular expression retains the two wrapped
shifts and signed-halfword narrowing. The original full-word phase argument is
preserved even though the PC reference's public argument is narrower.

The existing constructor fixture adds 219 smoke/dust/puff, 189 dispersing, 99 gas
and 60 alias cases: 1,182 owned cases in total. The real pool, RNG and movement
helpers run with guarded input/image/model/pool/global state, registration
snapshots, argument traces and ABI checks. Null inputs on rejected/gated paths,
wrapped angles and allocation-overlapping positions/velocities are included.
The saved JP sprite/sleep-gas/powder cohorts now contribute 398 construction
records / 560 calls / 1,770 descriptors; saved pre-update state and final RNG
seeds match. Mixed unsupported constructor sequences remain excluded. These are
instruction-oracle checks, not ordinary-play validation.

All thirteen images remain byte-exact. Recovery is 198 C functions / 119,128 text
bytes in 150 units, plus 1,346 rodata and six small-data bytes. All 24 tool tests
and 80-file Python formatting/lint pass. Inventory remains 519 provisional game
entries (204 reviewed), 449 SDK entries, one extent conflict, one gap, 37 call
targets and 329 pointer targets open. Continue remaining effect construction,
surface effects and all outstanding game/engine and executable/module recovery.


Smoke/dust/gas construction was committed as `87e35b7` (Codex). Movement trails
(`8003db48`, 676 bytes) and complete actor healing (`8003f2c4`, 700 bytes) now
match with default flags. Movement trails replace the former narrow
SpawnActorStepDust name: kind 0 is weather-gated dust, kind 1 is water spray,
and all other full-word values produce bubbles without reading velocity. Dust/
water negate signed horizontal velocity before shifting; bubbles use explicit
shifted vertical spacing. The original random draw counts are 16/16/8.

Healing's full-word mode replaces the earlier short prototype. Six unsigned
bone indices `{9,10,13,3,4,7}` initialize a local array, recovered as six exact
small-data bytes at `8008e928`; the following padding stays raw. The loop rereads
the signed model count for every bone. Each eligible bone gets two staggered
healing sprites. Even when none qualifies, the routine allocates twelve rising
rectangle particles at the root coordinate and consumes 60 RNG draws. Unknown
modes use the third palette, including values whose low half would be 0 or 1.

The existing constructor fixture adds 571 trail, 656 healing and 14 alias cases,
bringing its total to 2,423. Full pools, repeated single-slot eviction, null
unused velocity, signed halfword edges, source overlap, rejected dust and
post-allocation bone-count reload all pass. Saved JP sprite/sleep-gas/powder
records now contribute 776 supported construction records / 1,375 calls / 4,516
descriptors. Sprite and rectangle parent identities, saved initial state, RNG
seeds, registration snapshots, guarded memory and ABI match. Rendering and
ordinary play remain separate validation requirements.

All thirteen images remain exact. Recovery is 200 C functions / 120,504 text
bytes in 152 units, plus 1,346 rodata and twelve small-data bytes. All 24 tool
tests and 80-file Python checks pass. Inventory remains 519 provisional game
entries (206 reviewed), 449 SDK entries and the same extent/gap/37-call/329-pointer
boundaries. Continue explosion and other remaining game/engine functions; 200
recovered C functions is a progress milestone, not completion of GAME.EXE.


Movement/healing recovery was committed as `5c2cbee` (Codex). Complete explosion
construction (`8003ec74`, 1,220 bytes) and fuse sparks (`80041f58`, 428 bytes)
now match with the default compiler profile. Explosions retain four groups of
six flame particles for kind 0 and one group otherwise, their five-frame timing,
mode-dependent smoke spread, and a delayed eight-ember ring only for kind 0.
RNG use is 96 draws for the large variant and 30 for all others. Sound 51 is
called after construction except for the exact full-word kind 2; values with
low half 2 still play sound. Repeated position reads after allocation are kept.

Fuse sparks sample four control-point heights before allocating a point record.
The original one-iteration emitter loop and age expression remain, with the
existing weighted twelve-point initializer, gravity 2, lifetime 24 and yellow
color. Full VECTOR copying includes its fourth word, unlike sprite positions.
All four RNG draws precede allocation and input copying, including eviction.

The constructor fixture adds 330 explosion, 36 fuse and 24 alias checks, bringing
its total to 2,813 owned cases. Alias inputs include pool records and the RNG
state itself, verifying copy timing across groups and the pre-allocation fuse
samples. Single-slot eviction, wrapped emitter height, signed kinds, exact draw
counts and sound ordering pass. Actual pool, RNG, movement and weighted-point
initialization run; audio is an explicit observed/stubbed call boundary.

Existing JP sprite/sleep-gas/powder cohorts now supply 1,589 supported construction
records / 6,961 calls / 18,232 descriptors. Saved initial effect state, parents,
RNG seeds, registration snapshots, ABI and guarded memory all match. Unsupported
powder sequences remain excluded. These instruction records do not establish
ordinary play or rendering correctness.

All thirteen images remain byte-exact. Recovery is 202 C functions / 122,152 text
bytes in 154 units, plus 1,346 rodata and twelve small-data bytes. All 24 tool
tests and 80-file Python formatting/lint pass. Inventory remains 519 provisional
game entries (208 reviewed), 449 SDK entries, one extent conflict, one gap, 37
call targets and 329 pointer targets open. Next: remaining effect construction,
surface particles and outstanding game/engine and executable/module recovery.


Explosion/fuse recovery was committed as `5fc30b9` (Codex). Confusion powder
(`8004547c`, 536 bytes) and the actor flame fan (`8003f138`, 396 bytes) now
match under the default compiler profile. Powder also recovers its twenty-byte
local packed-color initializer at `80012a18`. The directional smoke particle
and all five directed twelve-point bursts preserve angle conversion, sampling
before each point allocation, two-tick delays, blend/gravity and packed color
stores. It uses no RNG. Only XYZ of a local VECTOR are assigned: the untouched
fourth stack word is copied by the point initializer. Do not initialize it or
copy the input VECTOR's fourth word instead.

The flame fan obtains part eleven's world point without checking the model part
count, creates eight delayed four-frame flames, and reloads actor yaw for every
particle. Its ten-degree steps are converted separately, shifted by -284 and
narrowed to a signed angle before adding yaw. The original asymmetric spread
is preserved; no active caller or original symbol name is claimed. Both routines
match as readable C without compiler exceptions or assembly barriers.

The constructor fixture adds 242 powder, 162 fan and ten alias cases. Its 3,227
owned cases check nonzero retained stack padding, pre-allocation position reads,
full pools and single-slot eviction, signed/high-bit yaw, missing part counts and
rotation pointers overlapping particle writes. Real movement, directed/weighted
initialization and pool code execute; the fan's world-point query is an explicit
observed/supplied boundary, alongside the existing sound boundary. The extracted
directed initializer oracle still passes all 192 weighted and 120 directed cases.

All 1,800 existing JP sprite/sleep-gas/powder construction records now replay,
with 9,233 calls / 24,879 descriptors and no unsupported command filtering in
these three cohorts. Guarded memory, initialization snapshots, ABI, saved effect
state and RNG seeds match. The existing records omit VECTOR padding, so its
preservation is independently checked in the owned cases. These remain
instruction-oracle checks, not ordinary-play or whole-rendering validation.

All thirteen builds remain exact. Recovery is 204 C functions / 123,084 text
bytes in 156 units, plus 1,366 rodata and twelve small-data bytes. All 24 tool
tests and 80-file Python formatting/lint pass. Inventory remains 519 provisional
game entries (210 reviewed), 449 SDK entries and the same extent/gap/37-call/
329-pointer boundaries. Continue surface particles and all remaining game/engine,
nonmatching drafts and executable/module recovery.


Powder/flame-fan recovery was committed as `aaa3ef7` (Codex). DrawWaterRipple
(`80044828..80044f98`, 1,904 bytes) now matches as readable C under the default
compiler profile. It preserves delayed-age gating, signed-halfword age wrap,
expiry before drawing, wrapped radius multiplication and byte color, four
quadrants in retail order, repeated signed plane divisions and their traps.
The unused model-part clear is retained. Each quadrant projects the center,
checks nonzero depth against the global limit and inclusive 192/152 screen
bounds, then projects the other three corners and submits at the average of
the two shifted depths. Negative nonzero depths are not rejected by this gate.

The shared POLY_FT4 SDK layout is now declared; the ripple template and flat-quad
submission helper remain external at their verified addresses. No image content
is imported. The local quadrant macro shares projection/culling code while
retaining the four sets of surface arithmetic and their load/store order.

`tools/check_surface_effects.py` extends the existing pool/particle machinery.
Its 1,404 owned returning cases and four explicit first-quadrant division traps
check age/lifetime edges, radius and slope overflow, negative extents, screen
edges, signed depth limits, color wrap, three list-removal positions, guarded
payloads/template, transform calls and ABI. The real transform/model update,
memset and pool removal execute. SDK matrix composition, projection and final
quad submission are explicit observed/supplied boundaries.

All 352 ripple records in the existing JP surface-drawing cohort pass (236
submitted quads). Ripple-bearing surface state replay passes 617 records /
55,990 updates, including delayed splash ripples and expiry. Saved geometry and
state agree; these instruction fixtures do not validate GPU output or ordinary
play. Private captures and generated results remain outside Git.

All thirteen image builds remain byte-exact. Recovery is 205 C functions /
124,988 text bytes in 157 units, with unchanged 1,366 rodata, twelve small-data
and 8,164 separately counted handwritten bytes. All 24 tool tests and 81-file
Python formatting/lint pass. Inventory has 519 provisional game entries (211
reviewed), 449 SDK entries and unchanged extent/gap/37-call/329-pointer boundaries.
Continue blood/surface effects
and the remaining game/engine, nonmatching and executable/module recovery.


Ripple recovery was committed as `123436a` (Codex). CreateBloodPool (`800414b0`,
64 bytes), DrawBloodPool (`800414f0`, 1,084 bytes) and SpawnBloodPool (`80041988`,
348 bytes) now match under the default compiler profile. The mask palette's
halfword access uses its verified GP-relative extern. SpawnBloodPool returns
the payload; its former void declaration is corrected and the corpse wrapper
continues to match. Templates/palette data stay external.

Construction preserves priority 9/handler 10, the full sixteen-byte position
copy after allocation, a 300-tick lifetime and the surface-height query. Missing
terrain rereads input Y and installs a flat plane; otherwise bound differences
wrap as halfwords and slope bits select X or Z rise. Other slope modes leave
allocated values untouched. Material classes 0x200/0x300 set age to lifetime
minus 128. The current-node pointer is sampled again before material handling,
matching writes/reads even when a node overlaps the allocated payload.

Drawing tests the previous age before expiry, including negative ages, then
uses the incremented/wrapped age for growth. Radius is (age + 20) * 10 below
40 and 600 afterwards. Either zero extent flattens all corners. Projection
uses corner three and the same inclusive screen/depth gates as ripples. Fade
below 128 submits an additive pass, changes only the blend bits and mask CLUT,
then submits a subtractive mask; otherwise the original template color is
submitted opaque. Repeated plane divisions, short geometry and color wrap stay
exact. Full GAME.EXE byte comparison includes the existing corpse wrapper.

The surface fixture adds 205 construction and 1,296 update cases. They cover
three allocation/full-pool states, all four slope modes, wet/dry materials,
missing/extreme heights, input and node overlap, post-query input/lifetime
changes, growth/fade boundaries, signed ages/extents, zero extent fallback,
projection gates, complete packet inputs, guards, list state and ABI. Actual
pool, memset and model-transform code execute. Terrain queries are explicitly
supplied/observed for constructor isolation; matrix composition, projection and
quad submission remain explicit rendering boundaries.

All 332 blood-pool records from the existing JP surface-drawing cohort match
(327 quads). Pool-bearing state replay passes 325 records / 38,917 updates.
Prior ripple checks still pass: 1,404 returning cases, four division traps,
352 drawing records / 236 quads and 617 state records / 55,990 updates. Counts
for the two state cohorts overlap by record and must not be added as unique
records. These are instruction fixtures, not ordinary-play or GPU validation.

Recovery is 208 C functions / 126,484 text bytes in 160 units; rodata, sdata
and separately reviewed handwritten coverage are unchanged. All thirteen builds,
24 tool tests and 81-file Python formatting/lint pass. Inventory is 519
provisional game entries (214 reviewed), 449 SDK entries and the unchanged
extent/gap/37-call/329-pointer boundaries. Continue blood-drop
motion/contact, remaining effects and all unfinished game/engine controllers,
nonmatching drafts and executable/module recovery.


Blood-pool recovery was committed as `7e2434a` (Codex). Seven adjacent blood-drop
routines now match as readable default-profile C: CreateBloodEffect (`80040110`,
64 bytes), DrawBloodEffect (`80040150`, 316), DrawAirborneBlood (`8004028c`,
1,080), DrawSubmergedBlood (`800406c4`, 584), DrawWallBlood (`8004090c`, 812),
DrawGroundBlood (`80040c38`, 1,128) and DrawWaterBlood (`800410a0`, 1,040).
This adds 5,024 matching text bytes. Templates and mask coordinates/palette
remain external; the halfword mask accesses use verified GP-relative externs.

Dispatch tests each previous age against lifetime, increments all four counters,
and suppresses callbacks while the incremented signed age is negative. Unknown
contact bytes take the airborne path; removal occurs only when no previous age
is alive. Airborne drops integrate before drawing, then apply gravity and probe
terrain. Dry impacts sound at the pre-clamp position for drop zero only. Wet
contacts reset age to lifetime minus 63; underwater probes may change the node
used for surface geometry. Failed second queries retain retail's unguarded node
access, unlike the guarded PC reference. This is preserved, not repaired here.

Wall stains retain unsigned slide loads, halfword corner arithmetic and floor
clamps. Ground/water corners retain repeated signed plane divisions and their
traps. Ground uses cyclic local corner indices with fixed output order. Water
grows after geometry, before projection; submerged drops move X/Z by signed
half velocity and grow after drawing. Fade boundaries and additive/subtractive
passes, inclusive screen/depth gates and accepted negative surface depths match.

`tools/check_blood_effects.py` reuses the existing pool/surface/terrain machines.
1,425 returning owned cases and thirteen explicit stopping cases cover age and
radius extremes, contact dispatch, list expiry, terrain materials/slopes and
second probes, division traps, null-node reads, projection gates, packet data,
saved-register ABI and owned memory guards. Null-node reads are fixture stopping
boundaries, consistent with the private capture filter; no PS1 exception claim
is made. Actual pool lifecycle, model-transform setup and memset execute.

All 316 existing JP blood drawing records / 228 quads pass. Real disc-map terrain
replay passes 548 blood-bearing state records / 50,824 updates / 303 sound events.
The state fixture predicts list ownership, compares original/rebuilt mutable
fields and terrain cursors, checks other bytes/guards and immutable map data,
then compares serialized final state and sound positions against the saved
records. SDK composition/projection, draw submission and sound are explicit
boundaries. These are instruction fixtures, not GPU or ordinary-play validation.

All thirteen images remain exact. Recovery is 215 C functions / 131,508 text
bytes in 167 units; rodata, sdata and handwritten coverage are unchanged.
All 24 tool tests and 82-file Python lint/format pass. Previous ripple/pool
fixtures remain passing. Inventory remains 519 provisional game entries
(221 reviewed), 449 SDK entries and the same extent/gap/37-call/329-pointer
boundaries. Continue blood emission/hit-impact construction and all remaining
game/engine, nonmatching and executable/module recovery.


Blood-drop motion/contact/drawing was committed as `cd1036f` (Codex). Four
adjacent constructors now match: SpawnImpactParticles (`80041ae4`, 432 bytes),
SpawnDirectionalBlood (`80041c94`, 460), SpawnNarrowImpactParticles (`80041e60`,
248) and SpawnHitBlood (`80042104`, 44), adding 1,184 text bytes.

Impact variants normalize the incoming VECTOR before allocation; the broad
variant consumes four RNG values first, while the narrow variant uses fixed
vertical controls. Both construct twelve weighted yellow particles. Directional
blood instead narrows each input coordinate without normalization, samples RNG
before allocation, writes all four packed-color bytes and returns the particle
payload. The return pointer explains an instruction omitted by the initial
void draft. Input direction is retained across allocation even when the source
aliases an evicted record; position is sampled by InitPointBurst afterwards.
The hit wrapper narrows yaw and supplies speed 100 / gravity 20.

`nonmatching/game.exe/blood_spawn.c` covers the full `80042130..8004264c`
emitter. It compiles to the correct 1,308-byte span with an 88-byte stack frame,
but nineteen instruction words differ in register allocation for the first
point-burst loop and saved yaw. The remaining instructions match. It stays
outside build ownership and C coverage, with no compiler exceptions or assembly
barriers. `tools/check_blood_spawns.py` links it separately at `801a0000` and
redirects only this entry in a third instruction machine, including wrapper calls.

The draft preserves three delayed weighted point bursts, phase toggling, four
precomputed drop velocities, one-to-four active drops, full position/padding
copies and signed speed/gravity arithmetic. Speed zero or one traps after the
first allocation/registration and RNG call; the phase has not toggled yet.
Retained invalid-speed behavior is explicit, rather than an early error return.

The construction fixture reuses the pool, weighted-particle scalar expectations,
RNG, trigonometry and bounded SDK normalization machinery. All 437 returning
owned cases and six zero-speed stopping cases pass original/rebuilt/draft runs,
including exhaustion/eviction, aliased positions/directions, packed color/pad,
input narrowing, negative/full-word speeds and gravities, guards, call order,
registration snapshots and ABI. Normalization and trigonometric helpers execute;
their bounded GTE fixture is not a full graphics/hardware emulator.

All 1,200 existing JP surface-construction records replay with no command
filtering: 2,270 calls / 7,475 descriptors. Mixed blood, impact, pool, ripple and
splash sequences execute actual terrain queries against disc maps. Complete
saved pre-update descriptors, RNG and phase match; original/rebuilt/draft memory
and traces agree, with immutable maps and guards checked separately. This is
construction evidence, not ordinary play or drawing validation.

All thirteen images remain exact. Recovery is 219 C functions / 132,692 text
bytes in 171 units; rodata/sdata/handwritten totals are unchanged. All 24 tool
tests and 83-file Python lint/format pass. Inventory is 519 provisional game
entries (225 reviewed), 449 SDK entries and unchanged extent/gap/37-call/
329-pointer boundaries. Continue blood-emitter matching, remaining game/engine
systems and all nonmatching/executable/module recovery; the full goal is unfinished.


Impact/directional-blood construction was committed as `401588d` (Codex).
The full SpawnBlood emitter (`80042130..8004264c`, 1,308 bytes) now matches
under the unchanged default compiler profile. The first point-burst loop counter
is reused for the final active-drop bound. This resolves all nineteen register
differences without extra code, assembly barriers or special compiler options.
The source has moved from `nonmatching` into normal build ownership.

The existing construction fixture now exercises original/rebuilt images directly;
its temporary third-machine draft redirect has been removed. All 437 returning
owned cases and six zero-speed stops pass. All 1,200 saved JP surface-construction
records / 2,270 calls / 7,475 descriptors pass, including mixed emitters and real
disc-map terrain queries. The earlier aliasing, RNG/allocation-order, phase,
padding and partial-state-before-trap evidence is retained. This still does not
establish GPU output or ordinary play.

All thirteen images remain byte-exact. Recovery is 220 C functions / 134,000 text
bytes in 172 units; other source/data totals are unchanged. All 24 tool tests
and 83-file Python checks pass. The standard inventory retains 519 provisional
game entries (226 reviewed), 449 SDK entries and the same extent/gap/37-call/
329-pointer boundaries. Next: weather and remaining effects, then further
game/engine recovery; outstanding controllers, terrain drafts and other images
remain part of the complete goal.


Blood-emitter completion was committed as `09ab61b` (Codex). Ten weather
functions now match under the default compiler profile: InitRain (`8004264c`,
312 bytes), SetRainDensity (`80042784`, 84), ResetRainBlock (`80042afc`, 256),
EnableWeather (`80042bfc`, 16), DisableWeather (`80042c0c`, 12), ClearWeather
(`80042c18`, 16), UpdateThunder (`80042c28`, 184), InitSnow (`80042ce0`, 228),
SetSnowDensity (`80042dc4`, 84) and ResetSnowBlock (`8004303c`, 224).

The 252-byte weather block contains sixteen three-word positions, a shared
velocity, color and sixteen signed countdowns; twelve intervening bytes remain
unidentified and untouched. Rain initializes eight blocks. Snow allocates
8 << density blocks and retains the existing post-weather callback. Both retain
uninitialized color/unknown bytes and thunder timers. Rain enables thunder only
for positive narrowed mode outside sequence kind 0x10. Clearing weather retains
callbacks and allocation contents, clearing only the enable flag and block pointer.

Block respawning uses the camera reference point, two RNG draws per particle
and mode-one terrain queries from Y=-0x40000000. Rain clears the current terrain
node before each query; snow retains it. Missing heights install -4 countdowns.
Both reread camera coordinates for each particle. Thunder retains halfword wrap,
the four-step flash, random delay and sound 43. A zero delay suppresses the final
sound because the zero-intensity flash branch takes precedence. Density setters
retain hardware shift behavior and division-by-zero stops, without validation
or a replacement density model.

`tools/check_weather.py` reuses the instruction/allocator/RNG/guard machinery.
112 initialization/allocation cases include actual allocator execution and two
exhaustion stops, plus explicit supplied null returns to cover caller branches
that the retail allocator normally cannot reach. 195 returning controls,
42 density traps, 10,317 thunder ticks and 112 respawns pass against scalar
state/call expectations. Guards, partial/retained bytes, call order, signed
arithmetic and ABI are checked. Terrain results, patterned screen drawing and
sound are explicit supplied/observed boundaries. These are owned instruction
fixtures, not captured weather drawing or ordinary-play evidence.

All thirteen images remain exact. Recovery is 230 C functions / 135,416 text
bytes in 177 units; rodata/sdata/handwritten totals are unchanged. All 24 tool
tests and 84-file Python formatting/lint pass. Continue complete rain/snow
drawing, remaining effects and the outstanding game/engine, nonmatching and
executable/module work. The full-game goal remains unfinished.


Weather setup/respawning/thunder was committed as `0de4a77` (Codex). DrawRain
(`800427d8..80042afc`, 804 bytes) and DrawSnow (`80042e18..8004303c`, 548)
now match under default flags, adding 1,352 text bytes. The 20-byte PsyQ LINE_G2
layout and external Gouraud-line submission helper are declared; image templates
remain external. The complete weather interval `8004264c..8004311c` is now C.

Both callbacks decrement all visited signed countdowns and keep the previous
value for activity. They advance the block pointer by one while advancing their
logical count by WeatherStride: density selects a leading prefix of blocks,
not every nth block. Exhausted blocks respawn through the recovered routines.
Rain samples line color and short line displacement from the first block once,
accepts negative nonzero projected line depth within the signed limit, and
checks only the second endpoint against inclusive 192/152 screen bounds.
The single splash tick occurs when the decremented counter equals -3; it counts
as live even when projection rejects it. Halfword wrap and reset timing remain.

Snow consumes one RNG value per previously positive flake, updates shared X/Z
velocity from a fresh movement vector, and draws a camera-facing sprite at the
offset position. Its last active flake leaves that velocity in the block.
Both sprite paths retain depth-times-four wrap, signed division and zero-divisor
stops. Model initialization/update order and retained template fields match.

`tools/check_weather_drawing.py` reuses weather, model, particle and sprite
instruction helpers. 858 returning ticks and two scale stops pass scalar
state/trace expectations, including 320 ticks carried through complete block
lifetimes. Cases cover delayed/expired/wrapped counters, density-prefix behavior,
empty/negative counts, coordinates and velocity overflow, first-block sampling,
projection/culling edges, template preservation, RNG ordering, actual respawns,
partial state before traps, owned guards and ABI. Actual movement, model updates,
transform setup, RNG and respawning execute. Matrix composition/projection,
submission and terrain heights are explicit supplied/observed boundaries.
These are not captured weather drawings or ordinary-play evidence.

All thirteen images remain exact. Recovery is 232 C functions / 136,768 text
bytes in 179 units, with other coverage totals unchanged. All 24 tool tests,
85-file Python checks and the earlier weather fixture pass. Continue game/engine
controllers and the remaining effect, terrain, nonmatching and image recovery.


Complete weather drawing was committed as `3a1fb5e` (Codex). Seven engine
packet helpers now match the contiguous `80043518..80043d70` interval
(2,136 bytes) under unchanged default flags. `gpu_packets.c` contains point and
rectangle tiles, Gouraud lines, texture-page changes, textured Gouraud quads,
flat textured quads and flat quads. The PsyQ tag/macros use actual 24-bit link
fields and retain the ordering-table tag's high byte. Inputs have only their
length and command bytes initialized before structure assignment; all colors,
coordinates, UVs, padding and other fields are copied as supplied.

Tiles emit a following draw-mode packet only for blend bit 4; lines always emit
one. Prepending both packets places the mode before its primitive in the DMA
chain. The page enables dithering and uses blend bits 0..1. Quad transparency
uses the signed low halfword's nonzero test. Point copies only twelve bytes,
leaving a separate input TILE's width/height untouched. Short blend parameters,
a short positive-bit test and direct work-base calls in both tile branches
reproduce the original code without special flags or compiler scaffolding.

`tools/check_gpu_packets.py` reuses the instruction, guarded-state and ABI
helpers. 756 primitive/alias cases, 845 texture-page coordinate cases and
54 consecutive submissions pass against scalar packet/link expectations.
Both actual SDK work-base accessors execute. Checks include retained input and
packet bytes, short argument narrowing, signed/wrapped depth offsets, forward
structure-copy overlap, ordering-table aliases and high-byte retention.
They establish CPU packet construction, not GPU rendering or ordinary play.

All thirteen images remain exact. Recovery is 239 C functions / 138,904 text
bytes in 180 units; rodata/sdata/handwritten totals are unchanged. All 24 tool
tests and 86-file Python checks pass. The hurt-controller draft was revisited:
reversing its short comparison fixes the two shift-order words but changes
register allocation and merges an earlier branch, producing 2,404 rather than
2,412 bytes. Prefix decrement, named short/int countdowns, helper inlining and
early returns do not resolve both differences. Its tracked draft is unchanged;
this remains an open matching boundary. Continue game/engine recovery and the
remaining terrain, controller and image work toward the complete goal.


Primitive submission was committed as `598141c` (Codex). Five screen-effect
functions now match `8003b3dc..8003c108` (3,372 bytes): DrawScreenBlend,
PrepareScreenBlend, DrawPatternedScreenBlend, DrawColorScreenBlend and
InitScreenBlendPattern. All use the unchanged default compiler profile.
The pattern initializer retains halfword expression boundaries and five modes:
uniform, horizontal, vertical, diagonal and four-quadrant delays. Other signed
pattern values leave all 64 cells untouched. Drawing caches even an unsupported
pattern value and reuses retained cells until that value changes.

Patterned drawing emits 64 Gouraud quads over a 320-by-240 region, with separate
0..255 clamps for cell delay and corner delay. The scratchpad quad retains its
link/padding bytes; the rectangle ends at (-160,120,40,30). A final draw-mode
packet precedes the grid in the DMA chain. Packed-color drawing overwrites the
command byte while retaining the supplied low 24-bit color, then submits a
translucent quad and blend mode. Both intensity APIs use short arguments.

Framebuffer blending always prepares mask packets at depth zero and publishes
the current game tick. It copies two page-zero sprites or four sprites for any
nonzero signed drawing page only when the wrapped signed tick difference is
less than nine. Negative differences and wrap remain eligible. Each sprite is
combined with its texture-page command through the real SDK MargePrim; failures
are ignored, as in retail. The preparatory chain enables mask writes, draws a
merged black/additive quad and disables mask writes in GPU traversal order. Templates
remain external and are named from their verified initializer coordinates.

`tools/check_screen_effects.py` reuses packet, guarded-memory and ABI helpers.
22 initializer cases, 304 patterned overlays, 210 packed-color overlays and
167 mask/framebuffer cases pass original/rebuilt scalar state/call expectations.
These cover cached and changed patterns, unsupported values, retained arbitrary
cell delays, both clamp stages, short/byte truncation, scratchpad/padding guards,
wrapped depth/tick arithmetic, drawing pages and SDK merge success/failure.
Both SDK work accessors, mask command creation, packet merging and the recovered
clamp execute directly. This is CPU packet evidence, not GPU pixels, saved
screen-effect capture or ordinary-play validation.

All thirteen images remain exact. Recovery is 244 C functions / 142,276 text
bytes in 185 units; other coverage totals are unchanged. All 24 tool tests and
87-file Python formatting/lint checks pass. Continue the remaining effect
callbacks/initialization and game/engine recovery; outstanding controller and
terrain drafts, SDK/startup audit and other images remain unfinished.


Screen effects were committed as `71c9bcf` (Codex). Nine functions / 2,052 bytes
now match: the effect reset wrapper, map initialization/update/clear, full effect
dispatcher, empty callback and texture animation/scroll constructors/removal.
Both map switch tables (132 bytes) compile exactly. Maps 0/9/16/17/18/19 create
two water-scroll layers with distinct speeds; maps 5/6/8 select rain, while map
15 chooses snow unless resource 16 selects rain. Map clearing retains its wider
0/5/6/7/8/15 selection. The update table explicitly records maps with only the
common ambient-water step. Existing null-player exits, RNG masks, packed screen
blend arguments and camera-relative wrapped coordinates remain unchanged.

DrawEffects follows each effect's next pointer after its callback. It then
samples weather enable/draw, restores the normal stack before the optional
post-weather callback, updates the current map and finally copies the game-tick
flame UVs. The fifth flame template is now declared alongside its four source
frames. Stack relocation uses the existing reviewed hardware operations grouped
as one asm statement per switch/restoration; these 48 inline assembly bytes
within the C unit are explicitly disclosed, not claimed as compiler-generated C.
No register pinning, padding or special compiler flags were introduced.
Texture removal deliberately advances through already removed predecessors:
consecutive matching nodes may remain on the active list despite being returned
to the free stack. Constructors keep allocator clearing and insertion order.

`check_map_effects.py` passes 64 constructor/reset cases, 240 map selections and
clears, nine removal lists, 378 ambient updates and 336 dispatch cases. Pool,
SDK RNG and weather clearing execute directly; unrecovered ambient emission,
weather initialization and final screen drawing are observed boundaries.
Checks cover signed/truncated map IDs, resource selection, null players, RNG
order, coordinate wrap, mutation during traversal, real self-removal, weather
callback replacement, scratchpad/normal-stack order, post-map UV sampling,
guards and ABI. The changed scratchpad macro also passes the existing terrain
probe draft's 371 owned and 144 flat-map cases. No GPU or ordinary-play result
is claimed. Texture animation/scroll callbacks remain the next connected work.

All thirteen images remain byte-exact. Recovery is 253 C functions / 144,328
text bytes in 191 units, plus 1,498 rodata bytes and twelve sdata bytes; the six
handwritten-function totals remain separate. Full-image and tool checks pass.
The complete goal remains active across all executables/modules and the open
controller/terrain drafts.


Mission effect selection/dispatch was committed as `db3126f` (Codex). Complete
texture animation and scrolling now match `8003c1e8..8003c848` (three functions,
1,632 bytes). Capturing each old byte timer in a local before the comparison,
and the animation's frame index before resetting its timer, reproduces the
original byte arithmetic and loads. Four chained RECT assignments preserve the
original copies; two 0/1 split flags retain their bitwise combination. No special
flags, assembly or compiler scaffolding are needed.

Animation queues a 24-byte SDK move packet after advancing the work pointer,
then wraps its frame through the signed remainder operation. A zero frame count
therefore traps after packet submission. Scroll initialization copies the
original texture to its buffer on timer zero, waits on one, and changes handler
on later byte values. Its immediate update still sees the previous timer;
interval reset and byte increment follow that call.

Scroll drawing splits the rectangle along signed halfword buffer differences,
queues top-left/top-right/bottom-left/bottom-right packets as needed, then updates
X and Y with signed remainder before publishing the work pointer. Negative
remainders, wrapped split coordinates, zero-sized SDK packets and partial state
on width/height division traps remain unchanged. The early zero-coordinate
source and first negative remainder in the existing water sequence are retained.

`check_texture_effects.py` passes 970 returning animation cases plus 28 frame
count stops, and 430 returning scroll cases plus 18 dimension stops. It covers
byte countdown/interval/frame edges, invalid frame indices, all split directions,
signed dimensions/coordinates, packet/work/ordering-table bytes, guards, ABI and
550 persistent animation ticks. The actual SDK move-packet constructor and work
accessors execute. All 1,200 existing JP water-scroll records (six maps, two
layers and 100 ticks each) pass state/submission replay, using actual recovered
map setup and pool allocation. No GPU pixels or ordinary-play claim is made.

All thirteen images remain exact; recovery is 256 C functions / 145,960 text
bytes in 194 units, with rodata/sdata/handwritten totals unchanged. Full-image
and tool checks pass. Continue the ambient/quad effect functions and remaining
game/engine work; complete executable/module recovery remains the active goal.


Texture animation/scrolling was committed as `d61d628` (Codex). Seven more
functions / 2,484 bytes now match: quad allocation/drawing, both wind emitters,
wind motion and ambient ripple/impact spawning. The QuadEffect payload keeps
8-byte offset/radius records, 6-byte rotations/velocities, four shared corners,
a template/parent, signed count/blend, 32-bit lifetime and motion callback.
The allocator defaults count to one. Drawing snapshots the template before
calling motion, increments age afterward, applies the signed depth and culling
gates and preserves the original lifetime/removal order. Negative nonzero depth
can pass; the submitted depth averages the fourth and first-three projections.

Leaves select wide or concentrated spread; the other template variant always
uses wide spread. Each batch emits eight particles and consumes 72 RNG values,
retaining per-particle wind reloads and age = -4 * requested batch count.
Signed nonpositive counts allocate nothing. Wind motion preserves delayed starts,
rotation wrap, arithmetic movement shifts and X/Z acceleration by signed shift.
Ambient ripples keep the optional camera-relative scatter, base-height query,
water-material mask and height store only on an eligible surface. Ambient impact
reloads the player's position after RNG, normalizes its direction in place,
quarters only X/Z and overrides the emitted particle lifetime to 120.

`check_quad_effects.py` passes 219 constructor/exhaustion cases, 30 wind updates
and 864 callback/lifetime/culling/template cases, including signed count/age
edges, halfword movement wrap, pool reuse and template mutation during motion.
The existing rotation/transform helpers execute; matrix composition, projection
and final submission are observed/supplied boundaries. From saved initial paper
states, 240 existing JP cases / 28,038 dispatcher calls also pass. Their four
paper motion bodies remain raw dependencies, explicitly outside this C batch;
the paper constructor's saved before/seed records are not replayed here.

`check_ambient_effects.py` passes 320 ripple/terrain cases and 36 impact cases,
including pool exhaustion and mutation of camera/player state during root RNG
calls. Actual RNG, SDK normalization (with the existing bounded GTE oracle),
ripple/directional-particle emitters and allocation execute. Terrain results are
supplied. Neither fixture claims GPU output or ordinary play.

All thirteen images remain byte-exact. Recovery is 263 C functions / 148,444
text bytes in 199 units; other coverage totals are unchanged. All 24 tool tests
and 91-file Python checks pass. Continue paper motion/construction and remaining
effect/engine recovery, then the outstanding controllers/terrain, SDK audit and
other executable/module work toward the complete active goal.


Quad/ambient recovery was committed as `2a84bfd` (Codex). The complete paper
constructor and four motion callbacks now match `80043fe8..800447e8` (five
functions / 2,048 bytes). Original negation/addition order and explicit low-half
age sampling reproduce the retail instructions under the default compiler.
The offset record's fourth halfword is now named radius, retaining its layout.

Construction allocates sixteen eight-particle batches. It samples part one once;
burst/scatter additionally resample part two for every batch. Burst deliberately
retains the duplicate yaw RNG call and overwritten value. Outward/rising radii
retain signed position subtraction/shift and halfword narrowing. Negative kinds
and all other values use scatter. Initial age/lifetime and zeroed fields follow
the original allocator and phase selection.

Motion preserves the delayed burst/scatter gates, short rotations and offsets,
fixed-point radial projections, signed vertical damping/gravity and phase order.
Burst becomes rising at its threshold; rising becomes outward. Rising's threshold
still runs with an empty particle count; burst's negative-age gate suppresses its
threshold check. The dispatcher increments age after each callback, so a phase
reset is followed by age one in the same tick.

`check_paper_effects.py` passes 56 constructor/exhaustion cases and 1,872 motion/
transition cases, including invalid kinds, differing model-point samples, INT32
age/lifetime/position edges, signed counts, halfword overflow, gravity sign edges
and ninth-particle aliasing. Pool, SDK RNG/trig and recovered movement run;
model world points are supplied. Complete replay of all 240 existing JP paper
cases now verifies 655 constructors, saved before/initial/after states, final RNG
seeds and 28,038 dispatcher calls. This extends the preceding initial-state-only
replay; it does not establish GPU output or ordinary play.

All thirteen images remain exact. Recovery is 268 C functions / 150,492 text
bytes in 201 units; read-only, small-data and handwritten totals are unchanged.
All 24 tool tests and 92-file Python checks pass. The provisional inventory has
519 game entries / 274 reviewed; it remains unsuitable as a completion denominator.
Continue texture setup and effect resource initialization, remaining game/engine
functions, open controller/terrain drafts and the other executable/module work.


Paper recovery was committed as `f7f4cde` (Codex). Effect resource initialization
(`8003a44c`, 1,780 bytes) and all three texture-template helpers
(`80043154..80043518`, 964 bytes) now match. No compiler exception or artificial
scaffolding is needed. Initialization establishes six contiguous explosion
sprites; the sixth is the existing smoke-puff template at `800c50ec`. The five
flame slots include the dispatcher's mutable fifth image.

InitEffects always allocates a fresh 64-record pool. Its signed image flag gates
archive loading/template initialization, is cleared before file acquisition, and
is never restored here. It relocates the archive, loads 34 TIM entries in their
original order, initializes the selected sprite/quad templates, publishes blood
mask coordinates/CLUT, frees the archive and prepares six framebuffer sprites.
The CLUT assignment precedes coordinate publication, retaining the original
reload/order. Archive entries 11/31 and PaperQuad remain untouched by this body.
The unclassified archive-slot-20 sprite remains neutrally named EffectSprite20.

Sprite setup retains blend/texture attribute bits, dimensions, centers, padding
and scale defaults. Quad setup clears the entire template, uses a fixed x*4
origin before the mode mask, narrows its shift, wraps UV bytes and sets neutral
colors. It deliberately leaves GPU length/command fields zero; draw helpers
supply those later. Signed/abnormal mode shifts retain the MIPS low-five-bit rule.

`check_effect_resources.py` passes 720 template/UV cases and 18 complete resource
sequences / 36 initialization calls. Owned TIMs exercise all three texture modes,
palette mutation, deferred/immediate sync, signed flags, archive relocation,
real allocator/free and reset, all template bytes, guards and ABI. File reads
and GPU uploads/sync are the existing graphics fixture's boundaries. The second
initialization in each sequence confirms that images are retained, a new pool
is allocated, the previous pool remains allocated, and the released archive
block can be reused for that pool. This is CPU instruction evidence, not GPU
pixels, mission captures or ordinary-play validation.

All thirteen images remain exact. Recovery is 272 C functions / 153,236 text
bytes in 203 units; rodata, sdata, inline and handwritten totals are unchanged.
All 24 tool tests and 93-file Python checks pass; provisional reviewed entries
now total 278 (272 C plus six handwritten functions). Continue the remaining
effect paths, then controller/terrain and broader engine work toward every
executable/module in the active goal.


Resource initialization was committed as `07b5b14` (Codex). Seven functions /
1,616 bytes now recover the contiguous `8003fac0..80040110` range: line-trail
allocation/drawing/sampling, projected-quad allocation/drawing and actor/foot
shadow drawing. The previously provisional AlternateWeaponTrailQuad is now
ActorShadowQuad, verified by its foot-based geometry and actor rendering caller.
The existing resource initializer uses that established name without changing code.

Line trails retain 48 packed screen points, saturating per-segment RGB increments
and removal only after drawing when marked finished. Sampling writes at the
signed current count before deciding whether to increment it; count saturates at
47, so repeated full writes use the last slot while drawing still uses count-1
segments. Null samples mark completion and return the retained signed count.
Malformed negative/oversized counts retain their original aliasing behavior.

Projected quads retain four external position pointers, an opaque 68-byte payload
region, a Gouraud template, parent and signed blend. Each position is transformed
and projected at the zero local vector; the wrapped sum of four raw depths is
shifted by four. This callback has no culling/lifetime/removal path.

Actor shadows forward the two foot records and signed width. Each foot Y takes
the larger of its position and stored floor height. Geometry preserves wrapped
midpoints, three-quarter short extents, the absolute-Y <= 1024 gate, real SDK
normalization, squared-width expansion and half-width perpendicular construction.
The fourth corner controls depth/screen rejection, then the other three are
projected and the template is copied after projection. Negative nonzero depths
can pass the original signed gate; averaged submission depth remains unchanged.

`check_effect_geometry.py` passes six constructor/exhaustion cases, 28 line
samples, 72 line draws/removals, 24 projected quads and 648 shadow cases. It checks
unaligned/overlapping samples, counts that alias metadata, RGB saturation,
INT32/INT16 arithmetic edges, floor selection, slope boundary, signed width,
zero/negative depths, culling edges, late template sampling, guards and ABI.
Real pool/clamp/transform/rotation and SDK normalization execute; normalization
reuses the existing bounded COP2 model, and projection/composition/submission
remain supplied or observed boundaries. No saved shadow capture, GPU output or
ordinary-play evidence is claimed.

All thirteen images remain exact. Recovery is 279 C functions / 154,852 text
bytes in 206 units, with other coverage totals unchanged. Continue the remaining
effect paths and game/engine recovery; complete image/module recovery remains
active beyond this increment. All 24 tool tests and 94-file Python checks pass;
the provisional inventory now has 285 reviewed game entries.


Shadow/geometry recovery was committed as `ae14c40` (Codex). Five further
functions / 1,684 text bytes now match: screen-overlay drawing (`8004311c`, 56),
fragment-effect creation and dispatch (`80045a84..80045b98`, 276), model-fragment
drawing/integration (`80046250`, 992) and story-sprite drawing (`80046b94`, 360).
The fragment draw unit owns its 32-byte identity-matrix initializer at `80012a2c`.

FragmentEffect owns an age, external translation velocity and allocated system.
Creation registers priority 10 / handler 11 before constructing the system.
Dispatch draws/integrates before testing the previous age against 60, so the
normal lifetime draws 62 times, then frees the system and removes the effect.
The draw routine keeps a zeroed coordinate, projects either three or four local
vertices, stores their screen coordinates, and emits a copied packet only when
raw depth is less than 8192. Zero/negative depths are not separately rejected.
SDK X rotation accumulates in one local matrix across fragments, resets at the
next draw call, and is multiplied into each fragment matrix. Translation adds
short velocity and external velocity with source wrapping; gravity narrows back
to a short. SDK MulMatrix's final word write also replaces the matrix pad.

`nonmatching/game.exe/fragment_init.c` recovers the complete 1,720-byte constructor
algorithm but is not yet an exact unit: 30 instruction words differ, primarily
initial constant placement and register allocation. No compiler exception,
register pinning or padding is used. It allocates 64 128-byte records plus a
four-byte header; preserves untouched allocation bytes; distributes matrix
positions on the original grid; recenters three random flat vertices; and builds
orthogonal directions with the real SDK normalization/cross product. All six
random UV interpolations overwrite the same u0 byte, intentionally retaining
that retail bug. The unused bounds-midpoint computation, 16 RNG calls per
fragment, delayed face advancement and zero-face division trap remain intact.
This draft is separately linked and executed by the fixture, not counted as C
coverage or quietly substituted into the exact image.

`check_fragment_effects.py` passes 42 construction/exhaustion/trap cases,
240 drawing/motion/cleanup cases and the complete 62-tick lifetime of a newly
created 64-fragment system, for retail, rebuilt and separately linked draft.
Cases include signed face counts, vertical/zero normalization directions, UV
retention, narrow speed/gravity, cumulative rotation, both primitive types,
negative/raw-depth boundaries, age overflow and free-list coalescing. Actual
pool/heap, RNG, normalization, matrix stack, X rotation, matrix multiplication
and packet accessors execute. The existing bounded COP2 model is extended for
cross-product and saturated matrix-vector operations; camera composition and
projection remain supplied boundaries. No saved fragment capture, GPU pixels
or ordinary-play claim is made.

The story sprite wrapper clears and updates a model coordinate, temporarily
adds 300 to the model depth limit, projects, then reloads/subtracts the limit.
Positive accepted depth scales each original signed sprite scale by 75*1024 /
(depth*4) for submission, then restores both original scales. Screen overlay
writes packed RGB plus the following pad byte, both signed scales, and draws at
priority one. The existing model-draw fixture adds 162 cases for these helpers,
including screen edges, depth/scale overflow, projection-time limit mutation,
draw-time sprite mutation, scale restoration, untouched fields, guards and ABI.

All thirteen images remain exact. Recovery is 284 C functions / 156,536 text
bytes in 210 units, 1,530 rodata bytes and twelve sdata bytes. The six handwritten
functions / 8,164 text-section bytes and 48 inline stack-switch bytes remain
separately disclosed. Continue constructor matching, broader game/engine work,
controller/terrain drafts and the remaining executables/modules. The provisional
inventory is not a completion denominator; this increment does not complete the
active goal.

All 24 tool tests and 95-file Python checks pass for this increment. The
provisional inventory remains 519 game entries with 290 reviewed.


Fragment/sprite recovery and the constructor draft were committed as `0d2bd7c`
(Codex). Five map-engine helpers / 1,280 bytes now match: InitMapModel (236),
RebaseMapModel (288), ReleaseMapModel (232), InitMapModelStorage (100) and
InitMapTextureAnimations (424). They establish the next streaming subsystem's
128 model slots (184 bytes each), 1,360 256-byte model-data pages, cell-slot
indices, scratch buffer and resident-map marker. Symbols/types are descriptive
T2 names verified against the allocator, compaction and mission-loader callers.

Both model helpers clear exactly the 180-byte ModelInstance, unconditionally
mark/relocate its shared header and create linked root/first-part coordinates.
They copy the part's signed origin and retain its Y as the root rotation pad.
RebaseMapModel subtracts the prior data base from already-relocated pointers and
preserves all three root translation words across the clear; other instance
state is rebuilt. The neighboring four-byte slot metadata remains untouched.

ReleaseMapModel rejects indices outside unsigned-short [0,128), treats first
page -1 as absent, and otherwise clears the signed page interval, resets the
slot's first/count fields and zeroes the shared header signature. It always
returns 0x4000 and does not free heap memory. Negative/zero counts still clear
metadata/signature; page bounds are not independently validated. Storage reset
clears the entire fixed 0x64000-byte region ending at the heap start, publishes
its four partition pointers and sets ResidentMap to -1. It leaves the separate
page-owner table untouched, and does not itself set each slot's first page to -1;
the mission loader performs those later initialization steps.

Texture animation setup narrows the map index, skips only sentinel -1, and
constructs paired 8x32 texture / 16x1 CLUT copy effects. Both retain the original
eight-frame coordinates and durations (3,1,2,4,3,1,2,1), with timer/frame starting
at zero from allocation. The palette settings are sampled after allocation;
late changes to the table are retained. The two effects stay synchronized through
repeated cycles.

`check_map_models.py` passes 120 initialization/rebase cases, two full storage
resets, 144 release cases, 96 animation-construction/exhaustion cases and 100
animation ticks (two full cycles for each member of the pair). Real coordinate
initialization, SDK rotations/memset, effect-pool reuse, texture movement packets
and ordering links execute. Owned fields, untouched tail/pad bytes, overflow,
invalid signed indices, empty/negative page intervals, guards and ABI are checked.
This does not yet exercise disk streaming or allocator compaction, GPU output or
ordinary-play validation.

All thirteen images remain exact. Recovery is 289 C functions / 157,816 text
bytes in 213 units; rodata, sdata, inline and handwritten totals are unchanged.
Continue the larger map-model allocation/compaction and mission loading paths,
then broader game/engine and remaining module/executable recovery. The active
goal remains incomplete.

All 24 tool tests and 96-file Python checks pass. The provisional inventory
now has 295 reviewed game entries (289 C and six handwritten functions).


The preceding map helper increment was committed as `f027294` (Codex). The complete
map-model cache allocator/compactor at `80047750` now matches all 1,824 bytes under
the default compiler profile. Its two nested searches and original expression
boundaries reproduce the retail instructions without compiler exceptions. Readable
C retains the first-free-slot selection, signed short page count, extra reserved
page for exact byte multiples, original search stride, scratch copy and linked
coordinate initialization. Slot exhaustion returns 0x5000; page exhaustion returns
0x6000. Map four uses six-unit vertical cells; other maps use sixteen-unit cells.
Coordinates and origins retain signed narrowing and arithmetic order.

Compaction uses the actual SDK overlapping memmove, rebases the moved header and
vertices, rebuilds the model coordinate links while preserving root translation,
then clears/refills ownership and publishes the new first page. A failed allocation
can mutate the cache: after the last occupied block is moved, the trailing gap is
not reconsidered in that call. A retry can succeed using the newly enlarged gap.
That behavior is preserved rather than replacing the algorithm with generic first fit.

The existing `check_map_models.py` fixture now adds 109 allocation/compaction/retry
operations. These include short coordinate narrowing, map-four spacing, partial
and nonpositive byte copies, page-size boundaries, exact/full storage, no free
slots, search overshoot, overlapping and successive compactions, failed-call
mutation, successful retry and release/reuse. Independent specified move plans,
full owned storage/page tables, model links, retained bytes, guards, call order
and ABI agree with retail and rebuilt instructions. Actual SDK memcpy/memmove,
coordinate setup and rotations execute. The earlier 120 setup/rebase, two storage
reset, 144 release, 96 animation-construction and 100 animation-tick checks still
pass. No private streaming capture, GPU pixels or ordinary-play evidence is claimed.

Recovery is now 290 C functions / 159,640 text bytes in 214 units, with rodata,
sdata and assembly totals unchanged. Continue map texture/resource loading and
mission streaming, broader engine/game recovery and all remaining executables
and modules; this increment does not complete the active goal.

All thirteen images remain byte-exact. All 24 tool tests and 96-file Python
format/lint checks pass. The provisional inventory has 296 reviewed game entries
(290 C and six handwritten functions); it remains a provisional inventory, not
a completion denominator.


Map cache recovery was committed as `5680bf0` (Codex). Map texture loading at
`80047fbc` now matches all 400 bytes. It formats the shared 64-byte resource path,
loads the main texture archive only when the signed map differs from ResidentMap,
and independently loads background textures when map settings contain bit two.
Sequences 16, 17, 186, 117 and 26 select mapBGe.arc; others select mapBG.arc.
Only map -1 invalidates ResidentMap here; a normal load retains its current value.
ModelDepthLimit samples the signed draw distance after loading and shifts by four.

The 20-byte map-render settings record contains draw distance, flags and two RGB
triples of short fields, corroborated by `8004c764` background-color accesses.
Its data and the original path strings remain raw dependencies. Symbols and types
have descriptive names; no original T2 symbol identity is asserted.

`check_map_resources.py` passes 444 map/sequence/cache/archive cases, running real
SDK sprintf/strrchr/strcat, bundle relocation, TIM parsing, palette processing and
heap release through the existing graphics file/upload/sync boundaries. Owned
archives contain zero through three images in the three texture modes. Cases
cover signed indices/narrowing, alternate-background boundaries, bit masks,
empty archives, signed depth shifts, resident invalidation, full path-buffer
retention, descriptor/heap bytes, call order, guards and ABI. Controlled file-load
mutations verify that flags, sequence and draw distance are sampled at the original
points and that a changed resident marker is retained. No disc-transport, GPU
pixel or ordinary-play evidence is claimed.

The shared graphics fixture now accepts a file-provider callback as well as its
existing fixed-buffer argument. Its prior 48 TIM/palette, 15 sprite, six bundle
and two loading-screen checks also pass. Recovery is 291 C functions / 160,040
text bytes in 215 units, with all other coverage totals unchanged. Next: the
complete mission map initialization and streaming paths, then broader game/engine
and the remaining executable/module work toward the active goal.

All thirteen images remain byte-exact. All 24 tool tests and 97-file Python
checks pass; the provisional inventory now contains 297 reviewed game entries.


Map texture recovery was committed as `616f9c4`. Work in progress: the complete
`LoadMissionMap` draft at `800482f4` emits 2,920 bytes with only three differing
instruction words (one independent subtract-by-three scheduled before, instead
of after, the two dimension loads). The body includes fog colors/backgrounds,
layout reset/parsing, player-centered limits, sequence-dependent whole-map loading,
resident-cell release, fixed/packed file copies and cache installation. It is not
yet counted as matching C. Its owned-state fixture now passes 30 complete
initialization cases against retail, rebuilt and separately linked draft code.

Review of `8004be14` and `8004bcc0` establishes that `8008eb66`, formerly called
DeathVoiceMode from its consumers, is MapStreamingBusy. Its audio consumers gate
loading death music while streaming is active. The pending source rename retains
addresses and instructions; other streaming fields now have descriptive names.


The mission initializer fixture checks fresh/resident maps, all background rotation
exceptions, signed map narrowing, fog/default color tables, map-four vertical
spacing, signed position limits, whole-map sequences 1/102, special kind gates
and their 147/179 exceptions, resident release/reuse and missing cell resources.
A controlled pack-load sequence change checks the late full-map override, and an
object-init settings change checks final distance sampling. Full owned cache,
page owners, model links, colors, file buffers, path bytes, guards, events and ABI
agree. Layout entry counts are checked independently of the dimension product.
Real strings, color conversion, model/coordinate setup, cache/release and streaming
reset instructions execute. File acquisition, model heap acquisition/release and
object initialization are supplied boundaries. Streaming reset tests include its
mission-kind early returns. No active disc streaming or ordinary play is claimed.

The shared streaming-busy rename changes neither consumer's compiled bytes. Exact
C coverage remains 291 functions / 160,040 bytes; LoadMissionMap remains a behavior-
verified draft with the three-word independent scheduling difference. Next: recover
the adjacent streaming audio/update paths and alternate map initialization, then
continue full game/engine and executable/module recovery. The goal remains active.

All thirteen images remain byte-exact. All 24 tool tests and 98-file Python
format/lint checks pass, along with the 30 mission-initialization fixture cases.


The complete mission initializer draft and its 30-case fixture were committed as
`711be06` (Codex). Streaming-audio update at `8004bcc0` now matches 340 bytes;
XA stop/resume/volume at `80016fec..800170c0` match another 212 bytes. They preserve
mission-kind suppression, the wait-for-XA branch, signed short fade subtraction,
CD pause retry, callback registration order and saved volume fallback. Sequences
30/216/179/245 increment the delay when a fade stops, then advance positive delay
again in that tick. Its low-byte wrap resets the delay without clearing the busy
flag; the main streaming updater owns that subsequent decision. Signed overflow
of the stop-time increment can instead leave a negative delay inactive.

`check_map_streaming.py` adds 84 XA controls cases and 1,375 map-audio operations.
These cover narrowed arguments, negative default volume, absent/retained track,
CD retries/nonzero replies, all state branches, short overflow, mission modes,
sequence neighbors, timer wrapping and a sustained fade plus its entire delay.
Controlled volume/VSync mutations verify sequence reload, retained fields and
track-pointer sampling. Real game-level XA controls execute through supplied
SDK serial-volume, callback-registration and CD-command boundaries. Owned state,
guards, intermediate call order and ABI agree with original and rebuilt code;
no audible output, active disc streaming or ordinary play is claimed.

Recovery is now 295 C functions / 160,592 text bytes in 217 units. The provisional
inventory has 301 reviewed game entries; other totals are unchanged. Next: the
complete main streaming updater and alternate map initialization, then the
remaining full-game/engine and executable/module work. The goal remains active.

All thirteen images remain byte-exact. All 24 tool tests and 99-file Python
checks pass, as do the 84 XA and 1,375 streaming-audio fixture operations.


Streaming audio/XA controls were committed as `b025450` (Codex). The complete
`UpdateMapStreaming` at `8004be14..8004c764` now matches all 2,384 bytes. It releases
outlying cached models when the player crosses a 16,000-unit threshold, with a
vertical-window condition on map four. Settings bit one suppresses releases.
Visible bounds have priority over the wider cache window; only missing cells with
bit 0x4000 and without bit 0x8000 request a read. Active XA requests a fade and
returns before changing busy/pending state. Successful reads retain the fixed
scratch buffer; completion installs the model, publishes even allocation-failure
codes, and keeps busy set for the pending-to-idle transition tick.

The map-four lower-Y ternary has a reproducible retail compiler edge: for a
nonpositive lower bound, its delay slot stores lowerY - 1 in MapStreamY while the
first loop comparison uses lowerY. The normal GCC 2.8.1 profile reproduces this
from the recovered C. The instruction fixture explicitly checks this underflow
and the empty-range case; do not silently repair it when porting the algorithm.
Both scans share ReadSelectedCell in source and retain independent final busy
updates; the compiler merges their common read path exactly without exceptional
flags, padding or register pinning.

`check_map_cells.py` adds 171 owned window/priority/read cases. They check early
mission/reset/all-loaded gates, signed narrowing, threshold neighbors, negative
positions, extreme wrapping, vertical releases, resource flags, request failures,
cache exhaustion and callback-time state changes. Fourteen sustained ticks run
actual BeginFileRead/PollFileRead through the existing CD fixture, including
not-ready, command retry, disk error, failed read, progress, completion, successive
cells and final idle. Three coupled updates execute streaming request, actual
XA stop/fade and the next cell request. Full cache/page/model/file state, path
retention, globals, guards, call order and ABI agree with retail/rebuilt code.
CD replies and resource lookup are supplied; no real disc transport or ordinary
play is claimed.

Recovery is now 296 C functions / 162,976 text bytes in 218 units. Continue alternate
map initialization, view/culling and map objects, resolve the remaining initializer
scheduling difference, then broader game/engine and executable/module recovery.
The complete goal remains active.

All thirteen images remain byte-exact. All 24 tool tests and 100-file Python
checks pass. The 171 cell cases, 14 file lifecycle ticks, three XA handoff updates
and 30 mission initializer cases pass. The provisional game inventory now has
302 reviewed entries, with its unresolved-boundary totals unchanged.


Full map-cell streaming recovery was committed as `4709ccc` (Codex). Work in
progress: `LoadStoryMap` at `80048e5c` is the alternate initializer called by the
event module's `800d1150` setup wrapper. The readable draft emits 4,792 bytes
against 4,868 retail, with frame 112 instead of 136; backgrounds already match
apart from frame offsets. It handles EVT/header or multiple region bounds,
resource-specific overrides and draw-distance additions. An owned fixture is
being added using the existing map-loader setup/model/cache evidence. The draft
is not yet validated or included in matching coverage.

This review also corrects the historical HiddenMissionCode alias at `8008ea98`
to the already established ModelDepthLimit in normal actor control. The map-eight
trigger sets the shared draw-distance limit to 1,750; it does not write a separate
mission identifier. The pending rename preserves addresses and behavior.


The complete story-map draft now passes 80 owned initialization cases against
retail and rebuilt instructions, including multi-region cache resets, overlapping
regions, X-only termination, first-match overrides, signed/unsigned bounds,
alternate scenery, missing cells and post-object depth/resource sampling. The
mission fixture's setup is shared; its 30 cases still pass. Original/rebuilt/draft
full owned state, guards, call order and ABI agree. The story draft remains 4,792
bytes against 4,868, with a 112-byte frame against 136; loop rotation and register
allocation/spills are unresolved. An explicit sentinel-break loop variant also
failed to match and was discarded. No matching coverage is claimed for this draft.

The ModelDepthLimit alias correction retains exact normal-control instructions.
Next: map-object loading and the view/culling path, alongside remaining matching
work for both complete initializers. The full-game goal remains active.

All thirteen images remain byte-exact; all 24 tool tests and 101-file Python
format/lint checks pass. Normal/ready controls pass 1,175 owned cases, 2,435
status cases and the existing 40,000 JP standing records after the alias rename.
Exact coverage remains 296 C functions / 162,976 text bytes in 218 units.


Story-map initialization and its owned fixture were committed as `b77ed5e`
(Codex). Nearby map visibility at `8004b0d4` now matches 920 bytes, and the map
renderer's separate length helper at `8004b46c` matches 208 bytes. The former
preserves half-cell ties, signed-short flattened index checks and the asymmetric
next/previous neighbor rule. A named rounded-Z temporary and its default/negative
branches reproduce the original join/register allocation with ordinary scalar C.
No padding, register pinning or exceptional compiler flags are used.

The nearby-model fixture passes 621 owned cases; the geometry fixture passes 345
vectors at each length entry, plus its existing cosine, movement, direction and
SDK edge checks. Coverage is 298 C functions / 164,104 text bytes in 220 units.
The provisional inventory has 304 reviewed game entries; unresolved totals remain
unchanged. Next: complete view-window/culling and object initialization, alongside
the recorded matching boundaries of both complete loader drafts. The goal remains
active beyond these helpers.

All thirteen images remain byte-exact. All 24 tool tests and 102-file Python
format/lint checks pass. Nearby visibility and both scalar length entries pass
the focused owned-state/arithmetic checks described above.


Nearby visibility and the renderer length helper were committed as `6dc3fe0`
(Codex). The complete `UpdateMapVisibility` at `8004b53c` now matches 1,924 bytes,
including 64 reviewed SDK inline GTE matrix-load bytes. Initial clear/direction/cell
index reuse and center-to-upper-bound reuse reproduce retail register allocation.
The first-page check precedes assigning the current slot pointer, preserving the
original conditional move. No padding or exceptional compiler flags are involved.

The routine clears active model visibility, preserves nearby models, computes the
eight-sector camera window and map-specific vertical bounds, then applies axis,
length and screen tests. Streaming's published maximum Y uses >= clipping and an
extra map-four row; the actual local culling scan clips only when maxY > height.
A maxY equal to height can therefore reach the next flattened row. Story mode
still consults the camera actor in the map-four layer-one height comparison.
These retail behaviors are retained rather than normalized into one generic bound.

The culling fixture passes 213 complete owned cases with actual nearby marking,
trigonometry and length instructions. Matrix control writes, clear-before-nearby
order, depth bands, callback arguments/return narrowing, full state and ABI agree.
Screen-projection replies are supplied; no projected-pixel or ordinary-play claim
is made. The shared nearby preparation still passes all 621 cases.

Coverage is now 299 C functions / 166,028 text bytes in 221 units. Next: the
36-point map-cell screen predicate at `8004a160`, then world rendering and map
objects. Loader/other matching drafts remain open, and the full goal stays active.

All thirteen images remain byte-exact. All 24 tool tests and 103-file Python
format/lint checks pass, along with 213 culling and 621 nearby-model cases.
The provisional inventory now has 305 reviewed game entries; its other totals
and unresolved boundary counts are unchanged.


Complete map culling was committed as `bfc668c` (Codex). The 36-point map-cell
screen predicate at `8004a160..8004b0d4` now matches all 3,956 bytes, including
144 reviewed SDK inline GTE screen-store bytes. Each of twelve triples executes
the raw RTPT helper at `80070d80`; this is distinct from the full RotTransPers3
ABI. Map four uses smaller vertical sample extents. All coordinates narrow to
signed shorts, inclusive screen limits are cached before projection, and only XY
acceptance is tested. Sample padding remains untouched. The private unrolled
macros have ordinary statement scope; wrapping them in do/while scopes changes
the pinned compiler's scheduling and produces eight extra bytes. The matching
source needs no exceptional flags, padding or game-register constraints.

`check_map_screen.py` passes 291 owned cases for every early-exit position,
coordinate/limit narrowing, inclusive edges, negative limits, cached globals,
scratch guards and projection input order. Eight coupled cases execute actual
view-window culling, nearby marking, distance and screen selection together.
The existing vertex fixture supplies RTPT results and now handles actual COP2
scratch loads and screen stores; its 133 software cases, 94 batched cases and
depth-overflow trap still pass. This verifies CPU decisions and GTE transport,
not full projection arithmetic, GPU pixels or ordinary play.

Coverage is now 300 C functions / 169,984 text bytes in 222 units. Continue with
world rendering at `8004c764` and map-object initialization, while retaining the
recorded matching boundaries of both loader drafts. The complete goal stays active.

All thirteen images remain byte-exact. All 24 tool tests and 104-file Python
format/lint checks pass, as do the 291 screen, eight coupled, 213 culling and
existing projection checks. The provisional inventory has 306 reviewed game
entries; other totals and unresolved boundaries are unchanged.


Map screen selection was committed as `cd13350` (Codex). The complete world
renderer at `8004c764..8004ce34` now has a 1,736-byte C draft against 1,744 retail.
Its 80-byte frame, register allocation and instructions through the final
background-color branches match. Two blue-adjustment branches still schedule the
short comparison load before the preceding green store; retail uses one extra
load-delay slot in each branch and a different pointer/result allocation. Keep
this boundary open: the renderer is not counted as matching source.

The draft preserves background-relative views and saved depth, alternating cloud
rotation, story/map draw modes, scratchpad culling, streaming-before-drawing,
loaded-slot counting, draw-failure visibility clearing, palette entries 248..255,
object/contact/action/audio sequencing and pitch-dependent background colors.
All-cells-loaded is set only on equality plus flag one and is never cleared here.
The color-effect blue test compares the original short plus 32, but below 247
stores the unadjusted low byte; preserve this retail behavior. Scalar temporaries
are reused across phases to reproduce the original allocation. A separate blue
multiply before clamping reproduces its original temporary and move. No padding,
compiler barriers, game-register constraints or exceptional flags were introduced.

`check_map_draw.py` passes 352 owned cases on original, rebuilt and independently
linked draft instructions. It covers all resident-map cases, view/color thresholds,
short/wrapped coordinates, exact -1 draw rejection, retained all-loaded state,
RNG/palette evolution, rotation wrap and controlled mid-call global/pointer changes.
RNG, scalar geometry and background matrix rotation execute. View/GPU submission,
culling, streaming and object updates are supplied boundaries already identified
separately. The saved RAM stack and sole scratch write are checked across culling.
This is CPU orchestration evidence, not GPU output or ordinary play.

Adjacent `FreeMap` at `8004ce34` matches all 68 bytes. Four cleanup cases execute
real model/free wrappers and allocator coalescing, including null and duplicate
pointers. The object cleanup boundary is supplied. Model globals intentionally
remain unchanged. Exact coverage is now 301 C functions / 170,052 text bytes in
223 units. Continue map-object loading, drawing/contact/action paths and the
remaining initializer/renderer matching boundaries. The full goal remains active.

All thirteen images remain byte-exact. All 24 tool tests and 105-file Python
format/lint checks pass. The provisional inventory has 307 reviewed game entries;
other totals and unresolved boundaries are unchanged. The renderer draft passes
352 cases and the exact cleanup wrapper passes four real allocator cases.


The world-renderer draft and map cleanup were committed as `96b51ca` (Codex).
`DrawMapObjects` at `80051410` (268 bytes) and `FreeMapObjects` at `8005151c`
(148 bytes) now match as one ordinary C unit. The dispatcher processes the
previously allocated flame-contact part, preserving its index, iterates actual
body contacts, starts actor burns/sound for kind < 3 or flag 0x40, unregisters
the flame contact, then draws static and dynamic objects with the original full
32-bit distance. Only -1 skips processing: another negative contact index still
updates the previous-index field and resets the iterator before removal/drawing.

The reviewed flame drawing helper at `8004f750` establishes the global part and
previous-index names. Object loader `8004ce78` establishes the model count and
model/static/dynamic/action pointers. Their detailed structures remain opaque
until the corresponding bodies are recovered; no invented field layouts are
needed for this dispatch/free unit.

`check_map_objects.py` passes 175 owned contact/dispatch cases using actual
collision iteration/removal, including high-bit contacts, zero contact counts,
inactive collision counts, actor eligibility, position reload after burning,
full-width draw distances and negative-index distinctions. Burn, positional sound
and the two drawing bodies are supplied boundaries. Sixteen cleanup cases run
actual model/free wrappers and the allocator, including null/duplicate models,
negative/narrowed counts, mid-loop count changes, later pointer reloads and two
full FreeMap-to-object-cleanup calls. Heap coalescing, complete owned state,
retained globals, guards, call order and ABI agree with retail/rebuilt code.
Dimension records are not released here; neither pointers nor counts are cleared.
This is CPU/state evidence, not GPU output or ordinary-play validation.

Exact coverage is now 303 C functions / 170,468 text bytes in 224 units. Continue
complete object initialization at `8004ce78` and the static/dynamic object drawing,
contact and action routines. The renderer and both map initializer matching
boundaries remain open, and the full goal remains active.

All thirteen images remain byte-exact. All 24 tool tests and 106-file Python
format/lint checks pass. The 352 renderer draft cases and four background cleanup
cases still pass after the shared object declarations. The provisional inventory
has 309 reviewed game entries; its other totals and unresolved boundaries are
unchanged. Object dispatch and cleanup pass all 175 and sixteen owned cases.


Object dispatch and cleanup were committed as `f04e282` (Codex). Complete
`InitMapObjects` at `8004ce78..8004dea0` now matches all 4,136 bytes. It selects
layout and model archive variants independently from the map/sequence/story flag,
loads eight effect sprites, creates model instances and computes signed half-height
values, copies dimensions, then constructs static, dynamic and action records.
The reviewed layouts are 24, 120 and 112 bytes, with 12-byte layout/bounds rows.
Model creation iterates the archive count, while pointer/dimension allocation uses
the OSD model count. A nonpositive model count retains the old model/dimension
pointers. Empty vertex lists publish -32767 in the model header's first word.

Static effect phase consumes actual RNG. Dynamic offsets preserve sine-before-
cosine computation, signed-short offset narrowing and store order, including
kind-nine's fixed 500-unit Y offset. Grid calculations retain unsigned shifts,
short wrapping, map-four six-unit layers and the unchecked cell lookup/fallback.
Action records retain the signed layout rotation in position.pad. The effect
archive and OSD are freed; the model archive remains referenced by the models.

The two sprite arrays are corroborated by drawing helper `8004f27c`. Reusing the
vertex-loop index for layout rows and the height extrema for cell coordinates
reproduces retail allocation. Typed translation-vector accesses agree with the
existing map-cache implementation. The final action target is read before clearing
its state, and its row advances inside the loop body. These ordinary C choices
match the original stores/delay slots without barriers, padding, register pinning
or exceptional compiler flags.

`check_map_object_loading.py` passes 174 owned layout/archive cases on retail,
rebuilt and independently linked C. It executes real string formatting, bundle
relocation, TIM parsing, sprite setup, model creation, heap allocation/free, RNG
and trigonometry. Checks cover every resource-selection branch, mid-load flag/
sequence changes, pre-relocated bundles, retained descriptors, empty/negative
vertex counts, model/archive count distinctions, every record family, coordinate
and cell wrapping, live bounds/position changes at cosine, guards and caller ABI.
Only file acquisition and GPU upload/sync are supplied. This is CPU state/resource
evidence, not physical-disc transport, rendered pixels or ordinary play.

Exact coverage is now 304 C functions / 174,604 text bytes in 225 units. Continue
object collision/contact, static/dynamic drawing and action updates, alongside
the remaining map initializer/renderer matching boundaries. The full goal remains
active beyond object initialization.

All thirteen images remain byte-exact. All 24 tool tests and 107-file Python
format/lint checks pass. The provisional inventory now has 310 reviewed game
entries; its other totals and unresolved boundaries are unchanged. The 174 loader,
175 dispatch, sixteen object cleanup, 352 renderer and four background cleanup
cases pass after the shared record declarations and new matching unit.


Complete object loading was committed as `5986da6` (Codex).
`UnregisterMapObjectCollision` at `8004e0d4` now matches 80 bytes. Its index is a
full signed integer, compared only against the signed-short dynamic-object count.
There is no nonnegative-index guard; only an exact -1 part index skips removal.
Other negative part indices still reach the underlying removal helper, which
then leaves them unchanged.

`RegisterMapObjectCollision` at `8004dea0` has a complete 560-byte draft against
564 retail bytes. All allocation, trigonometry, geometry writes and register
allocation agree; the final unsigned type-range test drops the retail
16-bit mask before comparing against two. Retain this one-instruction boundary
without padding or exceptional settings. Registration is not counted as matching.
It registers only a part index of -1. Kind five uses four separately sampled
cosine/sine calls and signed rotated X/Z extents, without absolute values. Other
kinds expand both horizontal dimensions to their signed maximum. Height is
300 minus the current bound top, narrowed to a short. The shared collision owner
stores the current object pointer, and kinds 5/6/7/20 receive flags 0x1200.

The existing object fixture now adds 333 owned registration/removal cases. They
execute actual collision allocation/removal and scalar trigonometry, checking
all type flags, signed dimension/angle edges, negative extents, last-slot use,
idempotent registration, complete register/remove cycles, full-width/wrapped
index addressing, count/sentinel distinctions, pointer/angle/bounds changes
between calls, retained fields, guards and ABI. Retail, rebuilt and independently
linked registration C agree. Existing 175 dispatch and sixteen cleanup cases
still pass. These are bounded CPU/state fixtures, not contact rendering or play.

Exact coverage is now 305 C functions / 174,684 text bytes in 226 units. Continue
the main object-contact handler at `8004e124`, drawing and action updates, while
retaining the registration and map-loader/renderer matching boundaries. The full
goal remains active.


All thirteen images remain byte-exact. All 24 tool tests and 107-file Python
format/lint checks pass. The provisional inventory has 311 reviewed game entries;
its other totals and unresolved boundaries are unchanged. The expanded object
fixture passes all 175 dispatch, sixteen cleanup and 333 bounds/removal cases.


Object collision removal and the registration draft were committed as `b1a4c6e`
(Codex). Complete `UpdateMapObjectContacts` at `8004e124..8004f168` now matches
4,164 text bytes and its 84-byte switch table. `FindMapObjectAction` at `8005e110`
also matches all 168 bytes. Both use the ordinary pinned compiler profile.

The contact handler preserves inactive/model/cell gates, actual iterator order,
self-removal, paired door direction signs, action-state activation, player-only
switches, barrel explosions, fragmentation, conditional item drops and kind-20
terrain-material clearing. The explosion projectile exclusion deliberately reads
ActorCollisions[object_index], not the current contact. Player switch exclusions
are full bit-pattern tests, not projectile-code comparisons. Fragments copy the
fourth translation word and retain the second bounds vector's pad. Signed extents,
trig shifts, the unused second local velocity initialization and call-time global
reloads remain intact. A negative action count returns zero from the lookup;
a zero/exhausted count returns -1. Duplicate rows select the first match.

The item-drop declaration now takes VECTOR *position as its second parameter.
Retail `8005b774` dereferences this argument when supplied and otherwise uses the
actor's held-item position. All previously recovered callers pass zero, so their
instructions remain unchanged. No item-creation body is newly claimed as C.

Keeping each destruction branch's terrain/drop operation in its original scope
reproduces instruction tail sharing. The signed packed door target is promoted
before extracting the low byte and shifting the high byte. Ordinary scalar reuse
then reproduces register allocation without barriers, register pinning or padding.

`check_map_object_contacts.py` passes 765 owned contact cases and 225 action
lookups across retail, rebuilt and independently linked C. Actual collision
iteration/removal, action lookup, alert publication, RNG and scalar trig execute.
Checks include all recovered switch arms, negative/unknown types, all 64 player
switch codes, duplicate/packed door targets, signed dimension/distance extremes,
RNG drop outcomes, terrain masks, cell/model/count/sentinel gates, multiple and
high-bit contacts, callback-time pointer/owner/yaw/count changes, complete owned
state, guards and caller ABI. Sound, rumble, effect/item creation and terrain
queries are observed/supplied boundaries. These are CPU/state checks, not rendered
pixels or ordinary-play evidence.

Exact coverage is now 307 C functions / 179,016 text bytes in 228 units, with
1,614 C rodata bytes. Continue object projection, static/dynamic drawing and action
updates. Registration and map loader/renderer matching gaps remain open; the full
goal remains active beyond this milestone.

All thirteen images remain byte-exact. All 24 tool tests and 108-file Python
format/lint checks pass. The provisional inventory now has 313 reviewed game
entries; its other totals and unresolved boundaries are unchanged. All 765
contact cases and 225 action lookups pass on the three instruction builds.


Object contacts and action lookup were committed as `39a843a` (Codex).
`IsMapObjectOnScreen` at `8004f168` now matches 276 bytes and
`UpdateMapObjectSound` at `8004fa90` matches 240 bytes. Projection narrows the
three coordinates into scratch RAM, sets zero translation and the current map
rotation, calls the original single-point RTPS SDK helper, stores SXY2 and applies
inclusive absolute XY bounds of 320/256. Depth is not tested. The existing SDK
matrix macros plus one screen store account for 68 inline instruction bytes;
these remain disclosed within the C unit. Input padding and unrelated scratch
words/control registers remain untouched.

Object sound kind 16 runs only during sequence 128, increments a seven-bit phase,
uses RNG on wrap and either delays by 63 or plays sound 0x2e before setting phase
one. Kind 17 adds the elapsed global VSync count to the current short phase,
publishes the full new timestamp, masks the reloaded phase to seven bits and
plays/reset at 24 or above. The timestamp is shared between objects. Other full
integer kinds do nothing; counters and sequence retain their halfword behavior.

`check_map_object_presentation.py` passes 57 screen and 574 sound cases across
retail, rebuilt and independently linked C. It extends the existing COP2 fixture
for RTPS responses and control writes, preserving actual transport instructions.
Tests cover narrowing, signed bounds, ignored depth, scratch/control retention,
late limit changes, sequence gating, RNG paths, repeated/wrapped clocks, shared
counters, callback-time updates, overlapping phase/timestamp state and ABI.
Projection arithmetic, VSync sampling and sound playback are supplied boundaries.
Existing vertex checks (133 scalar, 94 batched and the depth trap) and map screen
checks (291 samples and eight complete culling handoffs) still pass.

Exact coverage is now 309 C functions / 179,532 text bytes in 230 units. Continue
`DrawStaticMapObjects` at `8004fb80`, its sprite/flame helpers, dynamic drawing and
action updates. The static caller passes the full third kind parameter (3 or 5)
to `8004f27c`, even though the private caller decompile omits that argument;
the assembly keeps it in a2 and the callee distinguishes the two values. The full
goal remains active, including prior registration/map-loader/renderer gaps.

All thirteen images remain byte-exact. All 24 tool tests and 109-file Python
format/lint checks pass. The provisional inventory has 315 reviewed game entries;
its other totals and unresolved boundaries are unchanged. The 57 screen/574 sound
cases and existing vertex/map-cell regression cases all pass.


Object projection and ambient timing were committed as `af851b0` (Codex).
`DrawStaticMapObjects` at `8004fb80..800503b0` now matches all 2,096 bytes. It
handles both negative-kind effect/sound placements and nonnegative model indices,
using the original actor-versus-camera-target origin, signed Chebyshev distance,
wrapped distance*3/4 threshold, camera-pitch exclusions and quantized facing test.
Sound kinds 16/17 bypass pitch/facing checks after their distance gate. Effect
kinds 0/1/2/6 retain their flame type/scale; 3/5 pass the third animation kind
argument; 4 uses the separate sprite helper. Unknown effect kinds still traverse
the facing calculation before making no drawing call.

Model records use the signed header height for the 700-unit pitch exemption and
subtract its low halfword in screen-point formation. Objects at distance <= 3000
bypass projection; farther ones use the recovered short-coordinate predicate.
Each admitted model receives the placed position, phase/yaw/zero rotations,
root flag reset and draw-mode bit before UpdateModelPart and drawing. Model/list
pointers, kinds and counts retain their original resampling across stores/calls.
The header-height exemption ORs the draw mode, rather than assigning a constant.

Declaring the view components before the loop halfword, retaining camera-first
pitch comparisons and expressing the tall-model branch before the small-model
exclusions reproduce the original stack layout, loads and control flow. Ordinary
C now matches without compiler barriers, register pinning or special flags.

`check_map_object_drawing.py` passes 424 owned static drawing cases and five full
screen handoffs on retail, rebuilt and independently linked C. Actual map length,
SDK scalar matrix rotation, model-coordinate updates, ambient RNG/timing and
selected screen-predicate calls execute. Cases cover all effect dispatch arms,
pitch/near/far boundaries, signed/overflowing distances, short coordinates,
negative/large height words, rotation extremes, shared sound timing, cached view
components and callback-time model/kind/list/count changes. Complete records,
matrices, globals, retained fields, guards, call order and ABI agree. Effect/model
submission, clock samples and projection outputs remain bounded supplied inputs;
this does not establish pixels or ordinary play.

Exact coverage is 310 C functions / 181,628 text bytes in 231 units. Continue
sprite/flame helpers (`8004f27c`, `8004f57c`, `8004f750`), dynamic object drawing
at `80050db8` and action updates. The full goal and prior matching boundaries
remain active beyond static drawing.

All thirteen images remain byte-exact. All 24 tool tests and 110-file Python
format/lint checks pass. The inventory now has 316 reviewed game entries; its
other provisional counts and unresolved boundaries are unchanged. All 424 static
cases and five coupled screen handoffs pass on the three instruction builds.


Static drawing was committed as `7b14194` (Codex). The three placed-object sprite
helpers now match: `DrawMapObjectAnimation` at `8004f27c` (768 bytes),
`DrawMapObjectSprite` at `8004f57c` (468) and `DrawMapObjectFlame` at `8004f750`
(832). They use ordinary C and the unchanged compiler profile. Explicit low-byte
phase reads, short animation-table indices, X-before-Y scale stores and an
integer temporary for the saved collision sentinel reproduce retail codegen.

Animation preserves the two three-frame tables, six-bit counter, exact 3082
secondary scale bias, full-width kind comparison, unsigned sprite height,
signed/truncated vertical displacement and phase reload for rotation. Sprite7
preserves the eight-phase counter, unequal axis scales, color and attribute bits.
Both advance phases before projection, including offscreen frames. Scaling narrows
to short before negative-value saturation, and the division traps remain intact.

Flames preserve five height/offset branches, high-bit horizontal-offset selection,
phase advancement with bit 7 cleared, signed upper-byte comparison against the
previous collision and the single shared contact slot. Type-zero flames create a
contact after phase 45 even offscreen, with large bounds only for scale 4096.
The global coordinate uses the original placement, not the sprite-adjusted point.
The saved -1 sentinel is restored after coordinate update, and the current slot
is packed back into the phase after registration.

`check_map_object_sprites.py` passes 405 animation/sprite and 274 flame cases,
plus one full registration/contact-dispatch/removal/reuse cycle, on retail,
rebuilt and independently linked C. Actual memset, model-coordinate/scalar SDK
rotation, collision allocation, iteration and removal execute. Checks cover
phase/height/kind/scale edges, signed overflow, offscreen timing, zero-divisor
traps, repeated cycles, final collision slot, retained descriptor fields,
callback-time phase/position/template updates, complete matrices/state, guards
and ABI. The lifecycle case checks actor-kind/burn-flag eligibility and reuse by
a second flame. Projection, drawing, burn and sound outputs are bounded call
interfaces; this is not GPU output or ordinary-play validation.

Exact coverage is 313 C functions / 183,696 text bytes in 234 units. Continue
`DrawDynamicMapObjects` at `80050db8`, its kind-14 breakable helper at `800509bc`,
and object-action updates. Prior matching gaps and the complete multi-image goal
remain active.

All thirteen images remain byte-exact. All 24 tool tests and 111-file Python
format/lint checks pass. The provisional inventory now has 319 reviewed game
entries; other totals and unresolved boundaries are unchanged. All new sprite/
flame checks and the existing 175 dispatch, sixteen cleanup and 333 object
registration/removal cases pass.


Placed sprite/flame recovery was committed as `2054c82` (Codex).
`DrawDynamicMapObjects` at `80050db8..80051410` now matches 1,624 bytes, and
`DrawBreakingMapObject` at `800509bc..80050db8` matches 1,020 bytes. Both use the
normal toolchain. The kind-14 object field at +108 is now an explicit union:
it holds the attacking actor until remnant creation, then the remnant model.
The contact handler's renamed union member leaves all instructions unchanged.

Dynamic drawing preserves signed/short loop and state arithmetic, mode 3 for
kinds 6/7, actor-versus-view-target distance, tall-model/pitch exemptions, actual
collision registration/removal, cell availability and late model invalidation.
Its distance*3/4 truncates toward zero, unlike the static renderer's arithmetic
shift. Active types above 9 except 18 advance their timer before visibility and
model tests. Registration exceptions are kinds -1 and 19. Kind 9 uses placement
pad's low halfword as pitch; kind 18 copies all four contact-position words and
selects flame scale/offset flags from signed model offset and full-width pad.

Kind-14 breakage creates its remnant on state 1, plays impact sound on state 30,
and frees/inactivates the object above 80. Falling displacement and tilt retain
original short narrowing, clamps, trig sign/shift order, call-time state/yaw
reloads and the cached model pointer after sound. The remnant's header first
word supplies the attacker's saved yaw. Resource creation takes the object
pointer, even though the private breakage caller decompile omitted that argument.

An integer height offset after the narrowed/clamped displacement reproduces
retail load scheduling. Explicit pitch-removal/continue branches and the final
flame-height branch order reproduce the dynamic caller. No barriers, constrained
registers, padding or exceptional compiler settings were introduced.

`check_map_object_dynamic.py` passes 270 dynamic drawing/collision and 153 breaking
cases on retail, rebuilt and independently linked C. Actual registration/removal,
scalar trig and coordinate rotation execute. Checks include signed overflow,
phase/count/model/cell gates, pitch/distance/screen edges, type-specific model and
flame parameters, cached versus reloaded state, callback mutations, final contact
slot, complete owned records/guards and ABI. An 81-tick direct sequence and an
82-tick dynamic-to-breaking sequence cover creation, impact, motion, release,
invalidation and subsequent collision removal. Screen/model/flame presentation,
sound and remnant resource creation/release are supplied/observed boundaries;
these fixtures do not establish pixels or ordinary play.

Exact recovery is 315 C functions / 186,340 text bytes in 236 units. Next recover
remnant construction/free at `800503b0`/`8005081c`, then the neighboring object
update/action paths. The full goal and all earlier matching boundaries remain
active.

All thirteen images remain byte-exact. All 24 tool tests and 112-file Python
format/lint checks pass. The provisional inventory now has 321 reviewed game
entries; other totals and unresolved boundaries are unchanged. All 270 dynamic/
153 breaking cases and the existing 765 contact/225 lookup cases pass.


Dynamic drawing/breakage was committed as `61ffbb3` (Codex). Complete
`CreateMapObjectRemnant` at `800503b0` (1,132 bytes) and `FreeMapObjectRemnant`
at `8005081c` (96 bytes) now match as one ordinary C unit. The constructor
allocates a one-part model, copied header, three faces and copied vertex array.
It changes vertex Y -2000 to -1000, selects up to three faces with a zero-height
vertex among their first three vertices, and adds 17 modulo 256 to each nonzero
vertex's texture V. All four offsets are read, including a negative fourth
vertex offset; index formation retains signed right shift by three. Header face
count remains three even if fewer faces are selected, leaving unused face bytes
untouched. Copied root/part links and retained coordinate fields are not rewired.

The placed transform is published before updating the part. The attacker's
current signed yaw is then stored in the copied header's first word. Source header
is cached before allocations, while model selection for root/part copies and
attacker rotation after UpdateModelPart are reloaded. Cleanup is null-guarded and
releases faces, vertices, header and model in that order, reloading each header
pointer. All 1,228 bytes match under the unchanged compiler profile.

`check_map_object_remnant.py` passes 71 complete resource cases on retail,
rebuilt and independently linked C. Actual allocator/copy/SDK rotation/release
execute; an already verified allocator instance supplies expected component heap
transitions. Checks cover exact cloned fields, face eligibility and early stop,
fourth-only-zero exclusion, signed/unaligned vertex offsets, UV wrapping, retained
unused faces, zero counts, signed rotation/placement edges, cached source versus
resampled models, callback changes, null/duplicate release pointers, complete
heap/guards and ABI. Actual breaking-to-constructor handoffs verify the attacker
pointer is consumed before the union becomes the allocated remnant pointer.
Normal cleanup coalesces the complete owned heap. Model submission is an observed
boundary; this does not establish GPU output or ordinary play.

Exact coverage is 317 C functions / 187,568 text bytes in 237 units. Adjacent
helpers at `8005087c` (paired resource cleanup, 148 bytes) and `80050910` (texture
page bits, 172 bytes) currently have no direct callers or data pointers in the
provisional GAME inventory; their bodies are understood but remain uncounted.
Continue the object-action update path at `8005d78c` and related mission logic.
Prior matching gaps and the full multi-image goal remain active.

All thirteen images remain byte-exact. All 24 tool tests and 113-file Python
format/lint checks pass. The provisional inventory has 323 reviewed game entries;
other counts and unresolved boundaries are unchanged. All 71 owned remnant cases
pass across the three instruction builds.


Remnant construction/release was committed as `2b00f68` (Codex).
`UpdateMapObjectActions` at `8005d78c..8005e110` now matches all 2,436 text bytes
and the 88-byte jump table at `80012fb0`. The complete table contains 22 entries;
3/4/8 and 16..21 are explicit inactive cases. The routine uses no GP shortcuts,
handwritten game instructions or exceptional compiler options.

Actions are gated by the state high bit. Kind 0 advances translated doors for
26 updates, including the final step after clearing state. Kinds 1/2 decode two
unsigned byte targets, update only matching action owners, mask yaw to 4095 and
play the start sound on phase one. Duplicate targets can turn the same object
twice. Their final update clears after 32 but still rotates. Timed switch/effect
states retain the separate 60/150/150/300 limits and short wrap.

Kinds 6/7 clear their activation bit before rumble/terrain/sound work, requiring
repeated activation to progress. Their 31/41 transitions publish fragment bounds
and deactivate the object. Kind 7 raises the queried terrain by two and placement
Y by twenty. Both write the current terrain node at `8008e810`, distinct from
TerrainLastNode at `8008e80c`, and put the low byte of the global action count into
material 0x4400. Bounds use a separate global pair at `800c6a30` and retain its
second pad. The exact node and list pointers are resampled after callbacks.

Kind 9 queries the next rolling position, handles missing/too-high ground by
changing collision flags, fragmenting, invalidating the model/type and publishing
an alert. Otherwise it retains the signed absolute-height test, half-step branch,
250-unit vertical advance, wrapped position/contact updates, +113 rotation pad,
coordinate flag reset and 16-phase sound cadence. The -1 collision sentinel is
distinct from other negative values. Explicit integer height-difference arithmetic,
coordinate-vector access and scalar load order reproduce the original operations.

`check_map_object_actions.py` checks all branches, short/int extremes, zero and
negative counts, high action indices, packed/duplicate door targets, timer limits,
signed terrain thresholds, node/material transitions, callback-time pointer/state/
count changes, complete records/guards and ABI across retail/rebuilt/independent C.
Long sequences cover complete door/timer expiry, rolling cadence, stalled
single-activation collapse and reactivated 31/41-step collapse. The current
terrain and presentation/effect callbacks are bounded inputs; actual alert
publication executes. These fixtures are not ordinary-play or rendering evidence.

Exact recovery is 318 C functions / 190,004 text bytes in 238 units, with 1,702
C-generated read-only bytes. Continue mission/game object and actor/item engine
logic, retaining prior matching boundaries and the full multi-image goal.

All thirteen images remain byte-exact. All 24 tool tests and 114-file Python
format/lint checks pass. The provisional inventory has 324 reviewed game entries;
other counts and unresolved boundaries are unchanged. All 626 action cases pass
across retail, rebuilt and independently linked C. Continue with dropped-item
construction and its gameplay callers.


Mission object actions were committed as `adbbe92` (Codex). Complete item-pool
reset, allocation, registration and removal now match `800533ac..80053534`
(392 bytes), alongside stationary and thrown pickup constructors
`8005b65c..8005b98c` (816 bytes). Six new functions use ordinary scalar C and the
unchanged compiler profile. A shared owner assignment after the actor-position
branches resolves the thrown constructor's saved-register allocation naturally.

The verified item slot is 148 bytes: an eight-byte item/handler/next header and
140-byte shared payload. Its coordinate part starts at slot +16; velocity is
+104, owner +128, state +136 and floor height +140. Allocation clears 140 bytes
from the slot base, retaining the final eight bytes. Reset initializes all 32 free
pointers but the allocator consumes only the first 30. Exhaustion removes the
oldest active item's collision and list entry, recursively allocates the returned
slot, then clears it again. Removal preserves payload and next fields, returns
slots in LIFO order and ignores null/absent entries. Duplicate registration keeps
the original truncation/self-link behavior. Reset also clears six marker pointers
and sets the deferred item-reset flag.

Stationary pickups use handler 24, copy the identity matrix and all four supplied
position words, then publish a 400-unit collider with flags item|0x1200 and no
owner. Their floor height stays retained. Thrown pickups use handler 26 and an
explicit position or actor model part 1's world point, retain its fourth word,
assign owner only for a supplied actor, and set state one. Actual RNG chooses a
12-bit yaw; scalar move-vector X/Z are arithmetically shifted by six, Y is -200
and the velocity pad is 32. Terrain mode one supplies floor height minus 60;
missing terrain uses the current placement Y. Collider ownership reloads the
payload owner after collision allocation. Both return the payload pointer; prior
callers ignore it and remain byte-exact.

`check_item_pool.py` reuses existing MIPS/owned-state/ABI helpers. It checks the
complete pool/list/free stack, collisions, retained tail bytes, guarded source and
actor records, exact callback order and RNG state on retail, rebuilt and separately
linked C. Cases cover alternate storage/alignment, reset patterns, 30-slot
exhaustion/recycling, head/interior/tail removal, null/absent/duplicate entries,
negative collision indices, item narrowing/full integer flags, position/terrain
extremes and callback-time data changes. A complete creation/recycling/removal
sequence checks ownership returns to the free stack. World-space attachment and
terrain replies are supplied boundaries; this does not establish rendering or
ordinary play.

Exact recovery is 324 C functions / 191,212 text bytes in 240 units. Continue
pickup physics/update and collection (`8005ad28`, `8005b98c`, `8005baa0`) and the
shared item drawing path. Earlier nonmatching boundaries and the complete
multi-image goal remain active.

All thirteen images remain byte-exact. All 24 tool tests and 115-file Python
format/lint checks pass. The provisional inventory has 330 reviewed game entries;
other totals and unresolved boundaries are unchanged. The new fixture passes
90 pool cases, 205 pickup cases and 94 complete lifecycle transitions across all
three instruction builds. Existing 765 contact/225 lookup and 2,048 stealth/408
damage checks pass after the shared item declaration/layout changes.


Item pool/pickup construction was committed as `65ce5c4` (Codex). Complete
`UpdateItemMotion` (`8005ad28`, 812 bytes), `UpdateItemScaledMotion` (`8005b054`,
968 bytes) and `DrawItem` (`8005b41c`, 288 bytes) now match as ordinary C. The
payload +4 word is now flags; +112 is an SVECTOR model rotation. These refinements
preserve the established 140-byte payload and all earlier constructor offsets.

Unscaled motion copies all four position words, integrates full X/Y/Z velocity,
then queries terrain mode two. Nonzero state enables material/wall processing;
state above 500 traces the prior position with narrowed velocity. A hit copies
only XYZ and stops horizontal velocity/state. Missing ground rolls X/Z back,
uses an inclusive floor contact test and rolls Y back; if still above the floor
it stops horizontal motion. Water 0x200 probes 100 units below the first height;
0x300 also sets the water branch. Gravity is added before checking landing.
Landing clears gravity and clamps Y. Crossing a water surface sets flags bit one,
then emits ripple/splash at the next X/Z position with the old position pad.

Scaled motion multiplies each velocity by state with wrapped 32-bit products
and arithmetic shift twelve, adds the velocity pad directly to Y, and retains
velocity components on a ray hit. Missing terrain zeros scale, reverses X/Z,
uses a strict floor comparison and subtracts only the pad from Y; the original
zero-scale vertical subtraction still stores unchanged Y first. It probes 300
units below water. Landing keeps the pad. Its splash Z intentionally uses X
velocity again. Both variants return 1 on landing, 0 while active and -1 when
absolute coordinates exceed 0x1000000; signed INT_MIN retains the original
negative absolute value behavior. The out-of-range branch clears the pad and
stores current Y as the floor. Callback-time state/node/velocity changes and
post-effect bounds checks retain the retail order.

Drawing copies the payload's model rotation to the selected model's first part,
copies the complete 88-byte contact part into its root, clears root flags, updates
the first part with ZYX rotation and submits with draw mode one. Item/model lookup
is reloaded after the update callback. Existing parent pointers, matrix padding,
root rotation pad and unrelated model fields survive. A full payload pointer is
not confused with the enclosing slot argument.

`check_item_motion.py` passes 412 motion and 24 drawing cases on retail/rebuilt/
independently linked C. Cases cover all state/water/height branches, complete
records/guards and ABI, signed extremes and narrowing, repeated flight/landing
and water sequences, callback mutations, retained pads and the splash-coordinate
bug. Drawing runs actual scalar SDK ZYX rotation and compares submission state;
terrain/ray replies and effect/model submission are supplied/observed boundaries.
These are bounded CPU checks, not rendering or ordinary-play evidence.

Exact recovery is 327 C functions / 193,280 text bytes in 243 units. Continue
pickup flight/collection/settling handlers at `8005b98c`, `8005baa0`, `8005bdec`,
then remaining projectile/item controllers. Earlier nonmatching boundaries and
the full multi-image goal remain active.

All thirteen images remain byte-exact. All 24 tool tests and 116-file Python
format/lint checks pass. The provisional inventory has 333 reviewed game entries;
other totals and unresolved boundaries are unchanged. All 412 motion/24 drawing
cases and the existing 90 pool/205 pickup/94 lifecycle checks pass.


Item motion/drawing was committed as `ede2a14` (Codex). The complete thrown,
collectible and falling pickup handlers at `8005b98c..8005bed0` now match all
1,348 bytes (276/844/228) as one ordinary C unit. Signed short iterator results
and separately scoped contact-bit tests preserve the source branches. No GP
shortcuts or exceptional compilation options are used.

Thrown pickups remove collision/list ownership on a negative motion result.
Landing clears only collision ownership, changes handler to 24 and resets ticks;
payload owner remains. Drawing clears contact coordinate flags first. Contacts
without bits 0x200 or 0x2000 stop movement state. Falling pickups likewise clear
coordinate flags before drawing; non-body contacts immediately return to handler
24 without moving Y. Otherwise Y advances by 180 with signed wrap, clamping and
changing handler only when strictly greater than the saved floor.

Collectible pickups query Y-300 and retain the latest valid floor; a differing
height changes handler to 25 before drawing. Body contacts first obey the owner
restriction when the pickup collider has bit 0x4000. CurrentActor is then published
even for an actor rejected by later filters. Kind family 0x70, kinds 0xe5/0x1a,
flags 0xf00, actor state >=6, motion 0x513 and unavailable player stock all reject.
Save-state byte +0x7bc is now selected_character; the campaign loader at 80066244
copies it to CurrentCharacter, corroborating this pickup stock-table indexing.

Allowed pickups publish current motion/rotation pointers. Camera modes 17/19
and actor flag 0x1000 suppress the action change; motions 0x533..0x535 request
0x535, all others 0x800. Inventory increments as a byte after resampling CurrentActor
and the item after that callback. Selection refresh, player notification/sound,
collision removal and list removal follow, then collision iteration continues;
the real iterator stops when removal has made the part index negative. A non-body
0x100 contact on item 6 instead changes handler to 3, sets ticks 0x100 and collider
bits 0x4100, then emits explosion and cause-two alert at the current item position.

`RefreshActorItemSelection` at `80051a94` has a complete readable draft in
nonmatching: 80 versus 88 retail bytes. It calls forward selection then backward
selection when the selected quantity was nonzero, or only forward selection when
empty. The remaining difference is redundant actor/zero argument moves around
the two calls; it stays outside exact C coverage. Callback quantity changes do
not change the original branch's decision for the second call.

`check_pickup_control.py` checks owned state, guards, ABI and callback order for
all three handlers and the refresh draft. It executes real collision iteration,
removal, list unlink/free-stack updates, notification queue and alert publication.
Motion result, terrain, model draw, actor action/selection, sound and explosion
are explicit supplied/observed boundaries. These checks are separate from the
previously verified motion/drawing bodies and do not establish ordinary play.

Exact recovery is 330 C functions / 194,628 text bytes in 244 units. Continue the
item-selection/count/availability path around `8005176c..80051aec`, preserving
the refresh matching difference and all earlier boundaries. The full game and
multi-image goal remains active.

All thirteen images remain byte-exact. All 24 tool tests and 117-file Python
format/lint checks pass. The provisional inventory has 336 reviewed game entries;
other totals and unresolved boundaries are unchanged. The pickup fixture passes
404 handler cases and 18 standalone refresh cases across the three instruction
builds. The refresh draft remains excluded from exact coverage.


Pickup control was committed as `98dc914` (Codex). Complete inventory counting,
bidirectional search and selection at `8005176c..80051a94` now match 808 bytes,
along with the 88-byte refresh wrapper at `80051a94`. Integer item-index locals
recover the original selection register allocation naturally. The refresh's
empty-first conditional with explicit forward/backward calls resolves its earlier
80/88-byte boundary without padding or compiler exceptions.

Counting inspects exactly 21 byte quantities, returns a signed short distinct
count and optionally writes that count before the total quantity. Output aliases
retain the original store order. Search narrows the current index to a byte,
returns it unchanged when count is zero, and visits exactly 21 wrapped slots in
forward or backward order. Count and direction remain full-width integers;
unsatisfied or negative counts return 255. The previous SelectActorItem direction
prototype is corrected from short to int; every existing caller stays byte-exact.

Selection rejects high-bit selected IDs before counting, caches the old item,
resamples selection after counting and stores the search result before checking
its sentinel. Only the player changes icons or the signed-short cursor. The old
icon becomes RGB 96 and the new icon RGB 128, with all other sprite bytes retained.
Small inventories wrap the row; six or more kinds use a five-row scrolling window.
The original unchecked old index, signed-short cursor wrap and final upper clamp
remain. Refresh uses the initial selected quantity: occupied selection calls
forward then backward, empty selection calls forward only. Changes during the
first call do not alter that original decision.

`check_item_selection.py` passes 56 count, 2,304 search, 1,607 selection and 359
refresh cases on retail, rebuilt and independently linked C. All four bodies run,
including nested calls. Checks cover nullable/aliased outputs, complete guarded
actor/icon/global records, arithmetic/narrowing edges, high-bit sentinels,
non-player behavior, callback-time state changes and a full inventory-depletion
sequence. These are bounded CPU checks, not icon rendering or ordinary play.
The pickup fixture also passes its existing 404 handler and 18 refresh cases.

All thirteen images remain byte-exact. All 24 tool tests and 118-file Python
format/lint checks pass. Exact recovery is 334 C functions / 195,524 text bytes
in 246 units; C read-only/small-data and handwritten coverage are unchanged.
The provisional inventory has 340 reviewed game entries; other counts and
unresolved boundaries are unchanged. Consumption remains the earlier nonmatching
draft: integer index experiments do not recover its redundant move/register
allocation and have been discarded. Continue the item update/dispatch engine and
projectile controllers, preserving the full game and multi-image goal.


Inventory selection/refresh was committed as `16a1231` (Codex). Complete
TraceItemAim (`80052628`, 972 bytes) now matches ordinary C. The existing terrain
traversal draft supplied local type/algorithm context; the item variant has a
single surface-mode query per iteration, no water-material gate and no initial
extra query. A direct loop with an explicit missing-height break, followed by the
null-current-node return, recovers the retail branch placement without exceptions.

Nonpositive signed-short counts normalize direction with the actual SDK, reject
zero length and shift normalized components right four. Count zero derives the
sample count from original length shifted eight; negative counts use 62. Positive
counts copy the full supplied SVECTOR. Vertical-only steps return without copying
the shared result. Otherwise all four position words are copied and at least one
query executes, even when length-derived count is zero.

Nonzero node division takes one step. Zero division computes signed divisions to
X/Z node boundaries, uses the smaller quotient plus one with a minimum of one,
and subtracts that many samples without clamping to remaining count. Arithmetic
and the signed-short continuation test retain wrap. A vertical difference of at
least 500 clears TerrainCurrentNode after a skip; INT_MIN absolute-value wrap is
retained. Missing terrain returns the shared position, backing up one step only
when a current node remains. Original normalization overflow and INT_MIN/-1
boundary-division traps are preserved.

`check_item_aim_trace.py` reuses the existing normalization/GTE, owned-state and
terrain fixtures. All 177 supplied cases and 120 real-cell cases pass on retail,
rebuilt and independently linked C. Supplied cases compare an independent state
model, complete buffers/guards, query order, SDK inputs, ABI and trapping state.
They include aliasing, callback changes, signed extremes, missing-node cases,
count narrowing and division-zero fast traversal. Real-cell cases execute the
height query and cache updates directly. This is CPU evidence, not rendered aiming
or ordinary-play capture/replay.

All thirteen images remain byte-exact. All 24 tool tests and 119-file Python
format/lint checks pass. Exact recovery is 335 C functions / 196,496 text bytes
in 247 units; the provisional inventory has 341 reviewed game entries. Other
coverage totals and unresolved boundaries remain unchanged. Continue the complete
item dispatcher at `800529f4`, which also updates held models, aim/reticle state
and the exploration grid; retain the full multi-image goal.


Item aiming traversal was committed as `976b25c` (Codex). Complete UpdateItems
(`800529f4`, 2,488 bytes) now matches, together with ShowHeldActorItem/HideHeldActorItem
(`8005353c..8005356c`, 36/12 bytes). Pointer-based fallback construction and short
map-origin temporaries reproduce the original scheduling/register allocation.
All use the normal compiler profile and ordinary scalar C.

The dispatcher performs pending mission-item placement then clears its flag,
attaches the held model to player model part 11, resets its root matrix/flags,
updates its first part with ZYX rotation and submits draw mode one. The model
pointer is resampled for submission. Item traversal samples each slot's signed
handler and reloads next after the callback; callback link/table changes affect
remaining traversal. Held-item show uses the full integer model index, and hide
only clears the shared pointer.

Camera mode 20 increments the aim tick, normalizes the narrowed view direction,
traces terrain and obtains player model part zero's world point. Fallback targeting
extends the view direction by four. Signed wrapped dot products reject points
behind the attachment. Accepted points shift forward by direction>>3; distance
uses the original SDK Square0 signed-short component narrowing before square roots.
Reticle scale ranges from 4096 to 2048 at the original 4096/12288 distance bounds.
Grapple selection additionally traces valid grapple terrain, rejects non-forward
hits and uses gray feedback on failure. Successful aiming increments reticle
rotation by 0x4000. The actual screen-overlay setup writes RGB/padding and scales.
Camera mode six only publishes the camera vector and invalid horizontal distance;
other modes reset the aim tick. Uninitialized vector pads and reload ordering are
preserved rather than replaced with invented initialization.

Every update selects an exploration layer by player height divided by ten, maps
X/Z using signed-short map scales and packed byte origins, and clamps to a 20x15
grid. It marks the current cell, projects a four-unit move in facing direction,
then marks the inclusive rectangle between the two cells in the 45-byte bitmap.
Signed division/shift/product wrap is retained. After the move callback, position,
map tables, scales and bitmap pointer are resampled, while the layer index and
first packed origin remain cached.

`check_item_update.py` passes 542 owned cases and 18 show/update/hide sequences
across retail/rebuilt/independently linked C. It compares complete records/guards,
ABI, callbacks, reticle state, exploration bits and square-root inputs. SDK normal,
Square0 (with a bounded GTE transfer/command hook), scalar rotation/movement and
screen-overlay setup execute. Mission spawning, arbitrary item handlers, world
point, targeting and final draw submission are supplied/observed boundaries.
Checks cover callback mutation/relinking, model replacement, camera/count extremes,
positive/negative/zero aim dots, distance thresholds, GTE narrowing, bitmap edges,
layer transitions and movement-time changes. This is not ordinary-play or pixel
verification.

All thirteen images remain byte-exact. All 24 tool tests and 120-file Python
format/lint checks pass. Exact recovery is 338 C functions / 199,032 text bytes
in 249 units, with 344 reviewed game inventory entries. Other totals and unresolved
boundaries remain unchanged. Continue grapple terrain targeting (`8005bed0`) and
the deferred mission-item placement path, then remaining projectile controllers.
The complete game and multi-image goal remains active.


Item dispatch/held models were committed as `300522b` (Codex). Grapple targeting
at `8005bed0` now has a readable, behavior-checked draft in
`nonmatching/game.exe/grapple_aim_trace.c`. It compiles to 944 bytes against the
940-byte original; loop-invariant hoisting, register allocation and scheduling
remain different. It is not included in exact C coverage. No special compiler
flags, barriers, register pins or padding have been added.

The grapple variant copies all four source words before rejecting a vertical-only
step. Negative normalized counts use 46; the postdecrement continuation permits
one more query than the initial count. Missing terrain retries 1000 units lower
unless material class 0x100 forbids it. Material transitions 1000->3000,
2000->1000 and 3000->1000/2000 reject the ray. Node slope widths are compared
without the height query's world-unit scaling. An anchor must pass three strict
height thresholds and the final material gate; success stores height+30 and
subtracts half the X/Z step. Cached attachment height, signed wrap, short counts,
normalization traps and result padding are preserved.

`check_grapple_aim_trace.py` passes 315 supplied cases with an independent state
model and 160 real-cell cases on retail, rebuilt and independently linked draft
instructions. Complete guarded buffers, callback mutations, query order, SDK
square-root inputs and ABI are compared. This extends the existing instruction
fixtures, not ordinary-play capture/replay or grapple movement verification.
Exact coverage remains 338 C functions / 199,032 bytes in 249 units. Continue
mission-item placement and collectible controllers while retaining this explicit
matching boundary and the full multi-image goal.
All thirteen image checks, 24 tool tests and 121-file Python lint/format checks
pass for this increment.


The grapple targeting draft was committed as `2a1f44b` (Codex). Mission unlock
placement and collection now match exactly: PlaceMissionItemUnlocks
`80051dac`/440, PlaceItemUnlock `8005a9ec`/320 and ControlItemUnlock
`8005ab2c`/508. Direct table indexing preserves the original placement scheduling;
an integer temporary preserves the signed item load around drawing. No compiler
exceptions are used.

Placement caches the saved character, indexes the byte map/character table and
accepts record indices below 127. A saved stock byte of 255 causes a spawn at
(byte_coordinate-127)*1000+500; the fourth local position word remains untouched.
Map 13/character 2 independently checks placement record five after the first
spawn, including when that duplicates the primary placement. The map and second
record/stock are resampled after the callback; character remains cached.

Construction allocates/registers handler 27, copies the identity and all four
position words, queries surface height 2000 units above and snaps Y unless terrain
is missing. It creates a 400-unit collision box with item|0x1200 flags and no
owner. Collection temporarily substitutes display item 31 around DrawItem, then
restores the signed item. Only player contacts in state below six and outside
motion 0x513 qualify; the ordinary pickup's kind/stock/flags eligibility filters
do not apply. The existing camera/action gate chooses the pickup action, followed
by sound, saved stock zeroing, byte inventory increment, notification, selection
refresh, collision removal and unlinking. Shared actor/item/save values are
resampled at their original callback boundaries, and contact iteration continues
after removal.

`check_item_unlock.py` passes 118 construction cases, 233 mission-placement cases,
233 collection cases and 44 lifecycle steps across retail, rebuilt and independently
linked C. It reuses item/collision allocation, contact iteration, notification and
refresh instructions with full owned records/guards and ordered calls. Cases cover
signed and wrapped inputs, source aliasing, callback changes, duplicate placements,
post-collection respawn suppression and oldest-item recycling after 30 active
slots. Terrain, drawing, action, selection and sound remain observed/supplied
boundaries; this is not ordinary-play capture/replay.

All thirteen images are byte-exact; all 24 tool tests and 122-file Python
lint/format checks pass. Recovery is 341 C functions / 200,300 text bytes in 251
units; read-only/small-data and handwritten totals are unchanged. Continue the
provisional inventory audit with 347 reviewed game entries out of 519; its one
extent conflict, one gap and unresolved target counts remain unchanged. Continue the
grapple launcher, its state helpers and travel controller, then other projectile
and item controllers. The full game and multi-image goal remains active.


Mission unlock placement/collection was committed as `a7e53d5` (Codex). Complete
LaunchActorGrapple `80054404`/956 and its GetGrappleStatus/ReleaseGrapple/
GetGrapplePosition helpers `800547c0..80054810`/80 now match ordinary C. Keeping
the squared launch-drop calculation in a separate temporary reproduces retail
register allocation; explicit absent-grapple exits reproduce the helper branches.

Launch first resolves model part one's world point, even when a grapple already
exists. It then returns the active payload or rejects non-upward aim, a negative
horizontal-distance marker or zero total target distance, playing sound six on
failure. Successful launch allocates handler six/item zero, publishes the payload,
copies identity/world coordinates and derives signed travel ticks from target
distance divided by 600. The launch drop retains wrapped square/product/shift
arithmetic. Aim ticks increment with wrap, choose an alternating angular variation,
and adjust travel duration. The second horizontal rotation assignment uses the
already updated X component, preserving the original non-simultaneous rotation.

SDK normalization, trigonometry and cross products construct the velocity and
three negated matrix columns, including the vertical-vector alternative up axis.
The payload retains velocity pad four, its owner and speed 600. A second world
point query resamples actor model state and copies all four words into the shared
grapple position; point count clears last. Helpers report the full status word,
publish state two on release without unlinking, and always expose the shared
position. Absent status/release returns -1. Normalization traps retain partially
constructed item ownership rather than introducing cleanup absent from retail.

`check_grapple_launch.py` passes 170 launch cases (including eleven normalization
overflow traps) and fifteen helper/launch/release sequences on retail, rebuilt and
independently linked C. It reuses actual item ownership and SDK arithmetic with
the existing bounded GTE cross-product/normalization model. Full records, guards,
ABI, callback order, preserved GTE controls and trapping state are compared.
World-space attachment replies and sound remain supplied/observed boundaries;
this is not flight, rope rendering or ordinary-play capture/replay evidence.

All thirteen image checks, 24 tool tests and 123-file Python lint/format checks
pass. Exact recovery is 345 C functions / 201,336 text bytes in 252 units, with
351 reviewed game inventory entries. Other coverage and inventory boundaries are
unchanged. Continue the complete grapple travel controller at `80054810`, its
rope helpers `80054d14`/`80054ea8`, then the remaining projectile controllers.
The complete game and multi-image goal remains active.


Grapple launch/state helpers were committed as `e4499b4` (Codex). The rope
helpers DrawGrappleRope `80054d14`/404 and UpdateGrappleTrail `80054ea8`/476 now
match exactly under the normal compiler profile. ControlGrapple `80054810`/1284
has a complete behavior-checked draft that compiles to the same size. Remaining
differences are the anchored smoothing loop's count/index register assignment and
the flight velocity blend's temporary allocation/load scheduling. It is kept in
`nonmatching/` and excluded from exact coverage; no compiler barriers, padding,
register pins or special flags have been introduced.

Travel preserves the flying, anchored, pulling and removal phases. Flying blends
normalized target direction into velocity using the remaining ticks, normalizes
again, advances by speed and snaps to the target on expiry. Impact/sound execute
before the four-tick anchoring delay is published. Anchored samples smooth toward
the hand-to-hook line before drawing, then initialize the normalized pull and its
remaining distance. Pulling advances the shared player destination by 400 scaled
units per update; final removal clears the active pointer and unlinks the item.
Callback reloads, signed wrap, normalization traps, state-transition order and
untouched vector padding are retained.

Rope projection retains different depth scaling for its colors and ordering-table
submission. The second endpoint's blue channel uses the first endpoint's depth.
Trail append writes before checking the 64-point count limit: index 64 overlaps
ItemAimPosition and is intentionally not protected. Trail drawing resamples count
after callbacks, preserves overlapping source copies, and uses each preceding
sample's stored depth directly for submission.

`check_grapple_control.py` passes 327 travel cases (including one SDK normalization
trap), 147 rope cases and 215 lifecycle steps on retail, rebuilt and independently
linked C. The sequences include actual pool reset, grapple launch, travel, anchor,
pull and removal for alternating aim variations. Complete guarded records, ABI,
callback order and square-root inputs agree. Pool ownership, normalization, cross
products, trigonometry, clamps and both rope bodies execute. World points,
projection, final submissions, impact particles and sound remain explicit
boundaries. These checks do not establish rendered output or ordinary play.

All thirteen images remain byte-exact. All 24 tool tests and 124-file Python
format/lint checks pass. Exact recovery is 347 C functions / 202,216 text bytes
in 253 units, with 353 reviewed game inventory entries. Other coverage and
inventory boundaries are unchanged. Continue remaining projectile and item
controllers while retaining the travel and terrain-targeting matching boundaries.
The complete game and multi-image goal remains active.


Grapple rope/travel work was committed as `0a4b307` (Codex). The complete
ThrowActorShuriken `8005356c`/516 and ThrowActorKunai `80053d64`/520 now match
ordinary C. The last ItemObject word is identified as its WeaponTrail pointer;
other item-specific words retain their existing names/layout. No compiler
exceptions or instruction scaffolding are used.

Both constructors allocate an item before obtaining model part eleven's world
point, register the slot, copy all four position words and normalize direction.
They initialize gravity zero, actor ownership and speed 500/300, then allocate a
real weapon trail before constructing the orientation. Shuriken uses positive
Y as its usual up axis; kunai uses negative Y. Vertical velocity uses the special
negative-Y-to-Z axis. The first and third matrix columns are negated, while the
second remains positive. Collision setup retains signed slot indexing, 400/100/400
size, actor ownership and flags 0x5044. Normalization failures retain the original
partially allocated records rather than adding rollback.

`check_blade_launch.py` passes 98 construction cases (including six SDK
normalization traps) and 33 consecutive alternating launches on retail, rebuilt
and independently linked C. It reuses actual item/effect ownership, collision
allocation and SDK math with the existing bounded GTE model. Complete guarded
records, ABI, ordered callbacks and preserved GTE controls agree. Cases cover
vertical/zero/extreme vectors, source aliasing, callback-time changes, effect
exhaustion/replacement and oldest-item recycling at thirty active items. The
recycled item's old trail remains in the effect pool, as in retail. World-space
attachments are supplied; flight, rendering and ordinary play remain outside
these constructor checks.

Exact recovery is 349 C functions / 203,252 text bytes in 255 units, with 355
reviewed game inventory entries. All thirteen image checks, 24 tool tests and
125-file Python lint/format checks pass. Other coverage and inventory boundaries
are unchanged. Continue the full shuriken/kunai controllers and reuse the existing
private projectile records for their motion/contact evidence. The complete game
and multi-image goal remains active.


Blade construction was committed as `d234aff` (Codex). Complete ControlShuriken
`80053770`/1524 and ControlKunai `80053f6c`/1176 now have readable, behavior-checked
drafts in `nonmatching/`. They compile to the original text sizes and differ in
stack layout: shuriken uses a 152-byte frame versus retail's 160, and kunai uses
120 versus 128. Their projection locals agree; an eight-byte interval before the
later locals/saved registers remains unexplained. Explicit signed-short conversion
into an integer collision index and a separate pickup-flag skip reproduce retail
contact scheduling. No padding, unused objects, register pins or special compiler
flags have been introduced. These drafts replace no retail text.

Both controllers cache pre-motion velocity/speed, run scaled movement, preserve
speed decay/gravity thresholds and emit the original impact, sound and alert
sequence when motion stops. They project opposite ribbon edges, preserve signed
shift/narrowing and the depth threshold, and update the actual trail ring. Shuriken
spins by 227 per tick and rebuilds its resting basis when landing, then changes to
the collectible handler while retaining item ownership. Kunai removes itself on
landing. Negative motion removes without stopping the trail; body/weapon contacts
stop it without clearing the payload pointer. Those distinctions follow retail.

Contacts preserve body-owner exclusion, weapon index ordering, wrapped midpoint
arithmetic, object/pickup flags and continued iterator calls after removal.
Projectile speed clears on non-pickup object contact. Source callbacks may change
owner, position, speed, velocity or trail state; reload boundaries remain intact.
Shuriken's far-depth branch always calls trail shutdown, while kunai resamples the
pointer first. The mismatch is not hidden with a unified replacement helper.

`check_blade_control.py` passes 462 owned cases, including one SDK normalization
trap, and twelve slowing/landing/removal steps on retail, rebuilt and independently
linked C. Existing private projectile records also pass: 785 shuriken and 815 kunai
cases (all 1,600), with actual terrain queries and scaled motion on the user's MCD
resources. Recorded state, sounds/impacts/alerts/water cues, collision ownership,
complete owned buffers, ABI and callback order agree. Owned cases supply motion
and projection replies; record replay retains the old projection/final graphics,
impact and audio boundaries. Collision iteration/removal, trail-ring updates,
alert publication and bounded SDK math execute. This is instruction evidence,
not ordinary-play capture/replay or rendered output.

All thirteen images remain byte-exact; all 24 tool tests and 126-file Python
lint/format checks pass. Exact coverage remains 349 C functions / 203,252 text
bytes in 255 units, with 355 reviewed game inventory entries. Continue other
projectile/item controllers while retaining the explicit stack-layout boundaries.
The complete game and multi-image goal remains active.


Blade controller drafts were committed as `97aec61` (Codex). ControlCaltrops
`800553d0`/344 now matches normal C. SpawnActorCaltrops `80055084`/844 has a
complete behavior-checked draft compiling to 836 bytes: the compiler forwards the
random speed into the velocity products, whereas retail stores and reloads it.
Other instructions and stack layout agree. A slot-based store reproduces that
reload but changes the slot/payload register allocation and store addressing; it
was not retained. No barriers, casts used only to obstruct optimization, register
pins or exceptional flags have been added.

Scatter caches horizontal camera direction before allocating four item-five/
handler-two records. Actions 0x310/0x311 use opposite quarter-vector spreads and
model parts five/eleven, double the hand offset from actor X/Z, normalize and
clear Y again. Other actions scatter relative to facing yaw in 256-unit steps.
Each iteration resamples actor action/model/position, advances the real RNG and
scales velocity by (random&255)+52, then sets gravity 16 and actor-owned 400-unit
collision boxes with flags 0x5005. Normalization traps preserve partially allocated
ownership; the returned payload belongs to the fourth item.

The controller moves only unsettled items. Missing/out-of-bounds motion removes
collision and item ownership; landing plays sound 53 before clearing collision/
payload owners and publishing settled state one. Settled records skip movement
but still draw and process contacts. Any body contact removes the item; other
contacts clear speed unless the pickup flag 0x200 is present. Iterator behavior
and callback reloads are preserved.

`check_caltrops.py` passes 67 spawn cases (two normalization traps), 87 control
cases and thirteen lifecycle steps, including 32 spawned items and oldest-item
recycling. All 1,000 existing private caltrop records pass four-item construction,
final RNG and control-state/cue replay with actual terrain/motion. Complete owned
records, guards, collision ownership, callback ordering and ABI agree across
retail, rebuilt and independently linked C. World attachments, final drawing,
water effects and audio remain explicit boundaries. The replay uses existing
MCD import and instruction helpers; it is not ordinary-play capture/replay.

All thirteen images are byte-exact; all 24 tool tests and 127-file Python lint/
format checks pass. Exact recovery is 350 C functions / 203,596 text bytes in 256
units, with 356 reviewed game inventory entries. Other coverage and inventory
boundaries remain unchanged. Continue placement, explosive and remaining
projectile/item controllers while tracking the explicit spawn and blade matching
boundaries. The complete game and multi-image goal remains active.


Caltrop recovery was committed as `b9e79e8` (Codex). PlaceActorMine
`800560b0`/512 and ControlMine `800562b0`/580 now match the normal compiler
profile in `src/game.exe/item_mine.c`. Placement copies the full attachment
position after computing facing velocity, resamples actor yaw, and offsets X/Z
by velocity>>3. Missing or water terrain refunds the byte inventory with wrap,
plays sound six and unlinks the item; valid placement creates an unowned 400-unit
collision box with flags 0x5007. Owner/state/gravity assignment order reproduces
retail scheduling without compiler-only scaffolding.

Control snaps to valid terrain, removes on water but continues its current tick,
and draws before inspecting explosion state. Body contacts or weapon contacts
with flags 0x140 trigger explosion, full-duration alert and collision flag 0x100.
The next four updates grow all three collision extents by ticks*1000 with signed
short truncation, increment the wrapped counter and remove after four. Water
removal can leave collision index -1 before that same tick's blast-size writes;
the guarded fixture preserves this retail behavior instead of adding an early
return. Contact flags, callback changes and post-callback index reloads agree.

`check_item_mine.py` passes 131 placement cases, 70 control cases and eight
placement/trigger/blast/removal and failed-placement/retry steps on retail,
rebuilt and independently linked C. Actual item/collision ownership, contact
iteration, alert state and scalar SDK trigonometry execute; terrain/world replies,
explosion, final drawing and sound remain supplied/observed boundaries. Complete
guarded buffers, callback order and ABI agree. These are instruction fixtures,
not ordinary-play evidence.

All thirteen image checks, 24 tool tests and 128-file Python lint/format checks
pass. Exact recovery is 352 C functions / 204,688 text bytes in 257 units, with
358 reviewed game inventory entries. Other coverage and inventory boundaries
remain unchanged. Continue colored-rice placement/collection and the remaining
game/engine item controllers. The complete multi-image goal remains active.


Mine recovery was committed as `d905143` (Codex). PlaceActorColoredRice
`80055528`/596 and ControlColoredRice `8005577c`/624 now match the normal
compiler profile in `src/game.exe/item_colored_rice.c`. Reusing the finished
reservation-loop index for the constructor's collision index reproduces the
retail sign-extension schedule. No artificial compiler barriers or flags are used.

Placement checks the first five of six marker positions before allocation,
returns without a refund if all five are occupied, and scans them again after
world/terrain callbacks. It offsets the full attachment position by facing X/Z,
refunds missing/water terrain with byte wrap, or reserves the first empty color
and creates the unowned 200/400/200 collision box with flags 0x120c. If callbacks
fill the table after the first scan, construction still succeeds without adding
a reservation. ColoredRiceModels at 800c69f8 aliases the later ItemModels entries.

Control snaps to valid terrain and removes on water while continuing the tick.
It installs the selected color model before drawing. Body contact publishes
CurrentActor; only the owner below state six and outside action 0x513 can release
the reservation. Reservation release precedes the actor's status-effect rejection,
so a poisoned owner can free the color without collecting its item. Collection
preserves camera/status action gates, byte inventory wrap, notification before
selection refresh, sound seven and collision/list removal. Iteration continues,
with the actual disabled collision index preventing later contacts.

`check_colored_rice.py` passes 291 placement cases, 555 control cases and twelve
lifecycle steps, including full reservation saturation, blocked collection/color
reuse, collection and failed-placement retry. All 1,200 existing private JP marker
records pass construction and valid-marker updates with actual MCD terrain.
Retail, rebuilt and independently linked C agree on recorded states, refunds,
cues, collision fields and reservation state, plus complete guarded buffers,
callback order and ABI. Actual item/collision ownership, notifications and
selection refresh execute; world attachments, actor action/selection, drawing and
audio remain explicit boundaries. These checks are not ordinary-play evidence.

All thirteen images remain exact. The 24 tool tests and 129-file Python lint/
format checks pass. Exact recovery is 354 C functions / 205,908 text bytes in
258 units, with 360 reviewed game inventory entries. Other coverage/inventory
boundaries are unchanged. Continue grenade and other game/engine item controllers;
existing explosive records also contain mine cases for further terrain replay.
The complete multi-image goal remains active.


Colored-rice recovery was committed as `7389977` (Codex). ThrowActorGrenade
`80055a8c`/772 now matches in `src/game.exe/grenade_launch.c`. The complete
ControlGrenade `80055d90`/800 draft in `nonmatching/` emits 800 bytes but differs
in the bounce branch's gravity-constant register/load/store schedule: retail loads
velocity X before assigning gravity 16; C assigns gravity first. Other instructions
agree. Natural assignment/order/vector-macro variations did not resolve that
boundary; no barriers, unused padding or special flags were introduced.

Construction preserves normal 300-speed and wall 150-speed branches. Wall actions
0x310/0x311 choose parts five/eleven, cache horizontal camera direction, update X
before using that new X for Z, and double the attachment offset from the actor.
Missing terrain copies the actor's full position; valid queries do not snap Y.
Normalized velocity scales with signed wrapped arithmetic, gravity becomes 16,
and the actor owns a 400-unit collision box with flags 0x5006.

The controller always moves before processing fuse/blast age. Pre-explosion ages
increment with wrap and emit a fuse every fourth old tick. Ground contact either
halves velocity/speed and reflects Y, clears collision ownership then chooses a
random explosion, or becomes a collectible dud (submersion bypasses RNG). Drawing
precedes contact processing; every body/trigger contact can emit another explosion
and three-quarter-duration alert in the same tick. Non-pickup contacts clear speed.
At age 256 onward, collision radius grows by (age-255)*512 with short truncation,
then the counter increments and removes at 260; these ticks skip drawing.

`check_explosives.py` passes 75 launch cases (twelve SDK normalization traps), 591
control cases and fourteen contact-explosion/bounce/dud lifecycle steps across
retail, rebuilt and independently linked C. All 1,005 grenade and 1,007 mine
records from the existing private explosive oracle pass construction and applicable
updates, recorded geometry/state/cues, collision flags/size/ownership, RNG and
complete guarded buffers/ABI/callback order. This adds real-terrain validation for
mine placement, including 257 rejected/refunded placements. Actual MCD terrain,
ballistic motion, item/collision ownership, contact iteration, alert publication
and SDK math run. World attachments and final effects/drawing/audio are boundaries;
the bounded fuse callback reproduces the existing oracle's four RNG advances.
This is instruction evidence, not ordinary-play or rendered explosion evidence.

All thirteen images, 24 tool tests and 130-file Python lint/format checks pass.
Exact recovery is 355 C functions / 206,680 text bytes in 259 units, with 361
reviewed game inventory entries. The grenade controller draft is excluded from
those totals. Other coverage/inventory boundaries remain unchanged. Continue
smoke and other remaining game/engine projectile/item controllers; the same private
explosive dataset contains 925 smoke cases. The complete multi-image goal is active.


Grenade construction/control verification was committed as `7e954ab` (Codex).
ThrowActorSmokeBomb `80057444`/1068 now matches the normal profile in
`src/game.exe/smoke_bomb_launch.c`. ControlSmokeBomb `80057870`/656 has a
complete behavior-checked draft in `nonmatching/`, with the same bounce gravity
load/constant/store scheduling difference as the grenade controller. Its text
size and all other instructions agree. Using unsigned-short timer samples in the
SDK vector macro reproduces retail's collision-size loads. No barriers, artificial
padding or special compiler flags were introduced.

Construction caches owner/yaw before callbacks. Wall throws use the sequential
camera X/Z direction adjustment, part-five/eleven attachments and 150-speed path;
missing terrain falls back to the full actor position. Normal placement uses part
one and facing displacement 3*velocity>>3, retries at the unshifted attachment if
that query misses, and retains the missing-height sentinel if both fail. It then
reads the current terrain node, including a stale node when supplied; material
classes 0x200/0x300 suppress smoke and use flags 0x100a, otherwise flags 0x500a.
There is no invented refund or early return. The constructor preserves retail's
explicit wall-path flag assignment and creates an actor-owned 40/20/40 collider.

Control moves/bounces only at age zero; settling starts age one. Nonzero ages draw
before incrementing and remove after 80, including submerged records. Dry records
emit kind-two smoke 600 units above at ages eight/40 and kind-one smoke 1500 above
at sixteen, play sound 52 at six, and grow X/Z collision extents to age*64-800 at
ages 33..64 while setting height 4000. Callback-time timer, wet-state and collision
index changes are resampled at the retail boundaries. The full position pad and
signed wrap/narrowing are preserved.

`check_smoke_bombs.py` passes 167 launch cases (two SDK normalization traps),
507 control cases and 252 complete dry/submerged/wall-thrown lifecycle steps.
The shared explosive replay also passes all 925 existing private smoke records,
with actual MCD terrain and ballistic motion. Together with the preceding checks,
all 2,937 retained grenade/mine/smoke records now pass; the original oracle's
excluded undefined-read inputs are not claimed as recordings. Full guarded state,
callback order and ABI supplement recorded construction/update state, cues,
collision fields and RNG. World attachments, smoke submission, final drawing and
audio remain explicit boundaries; this is not ordinary-play or rendered smoke
validation. The generalized replay/step helpers also retain all grenade/mine checks.

All thirteen images, 24 tool tests and 131-file Python lint/format checks pass.
Exact recovery is 356 C functions / 207,748 text bytes in 260 units, with 362
reviewed game inventory entries. Both bounce-controller drafts remain excluded
from exact coverage. Other boundaries are unchanged. Continue poisoned-rice and
remaining game/engine projectile/item controllers, then revisit the shared bounce
scheduling difference. The complete multi-image goal remains active.


Smoke-bomb recovery was committed as `87bd755` (Codex). ThrowActorPoisonedRice
`80057b00`/828, FindRiceTarget `80057e3c`/424 and ControlPoisonedRice
`80057fe4`/1032 now match normal C in `src/game.exe/poisoned_rice.c`. Storing the
best distance before the winning actor and expressing the map-specific status
as a conditional mask resolve the last target/controller register differences.
The controller ends at 800583ec; the adjacent eight-byte return stub is already
a separate provisional spim entry and remains untouched. ItemObject offset 0x7c
is now named and typed as the rice bait target pointer; its ABI is unchanged.

Construction preserves normal/wall attachment paths and sequential wall direction
arithmetic. Both paths retain normalized 4096-scale velocity with speed 200;
they do not prematurely scale it like grenade construction. Normal placement
queries 500 units above and snaps to valid terrain, while wall placement only
checks for missing terrain; failures copy the full actor position. Yaw is resampled
after callbacks, real model-part rotation builds the basis, and collision ownership
uses the actor with a 400-unit box and flags 0x500b.

The target search excludes the owner, flag eight and states ten/eleven, keeps
inclusive vertical 4000 and horizontal 8000 bounds (including the original abs
INT_MIN behavior), and uses VectorNormalS's squared-length result with an actual
normalized terrain traversal. Equal-distance candidates retain the first winner.
The actor-count loop and origin/actor data reload at their original boundaries.

Control temporarily subtracts 150 before scaled motion and leaves that offset on
negative-result removal. Live rice restores Y, spins X by 341 while moving, adds
gravity above its floor or loses speed according to penetration and a four-unit
step, then clears collision ownership when stopped. One in sixteen ticks, selected
by the payload address, checks terrain and assigns/restores bait targets. Body
contact restores any bait before evaluating pickup/status gates. Owners regain a
wrapped byte inventory item with notification/selection/sound; other eligible
actors receive poison, or burning specifically on map 12. Actor-type motion
exceptions, statuses, early collision removal and continued iteration are preserved.

`check_poisoned_rice.py` passes 31 launch cases (two normalization traps), 720
controller cases, 63 targeting cases and a 52-step settling/collection sequence.
All 1,500 existing JP launch/update records and 1,000 nearest-target records pass
with actual MCD terrain, scaled motion and normalized ray traversal. Complete
owned buffers, callback order and ABI agree across retail, rebuilt and independently
linked C, supplementing recorded geometry/state/cues and collision ownership.
Actual item/collision ownership, SDK normalization/rotation, notification and
selection-refresh instructions execute. Owned cases supply motion, terrain, ray
or nearest-target outcomes; world points, bait setup/restoration, actor actions/
selection, final drawing and audio are explicit boundaries. The previously
recovered bait helpers remain independently covered by check_actor_notice.py;
these item checks do not claim ordinary-play or full AI-session validation.

All thirteen image checks, 24 tool tests and 132-file Python lint/format checks
pass. Exact recovery is 359 C functions / 210,032 text bytes in 261 units, with
365 reviewed game inventory entries. Other inventory and coverage boundaries
remain unchanged. Revisit the shared grenade/smoke bounce scheduling difference,
then continue the remaining game/engine projectile and item paths. The complete
multi-image goal remains active.


Poisoned-rice recovery was committed as `777e800` (Codex). The subsequent bounce
review compared T1 MoveKorogari and a normal used X-velocity temporary against the
retail load/store sequence. Neither resolved it; the grenade/smoke sources remain
unchanged. T1's rolling physics and division rounding differ and were not imported.

ThrowActorSleepingBomb `80059c3c`/772 now matches the normal profile in
`src/game.exe/sleeping_bomb_launch.c`. Construction shares the verified grenade
normal/wall geometry, normalization and missing-terrain fallback, but uses item
18/handler 14, explicitly resets age, starts gravity at eight and creates an
actor-owned 400-unit collider with flags 0x1212. These differences retain callback
resampling and wrapped arithmetic.

ControlSleepingBomb `80059f40`/712 has a complete behavior-checked draft. Its size
and instructions agree except for the same three-instruction bounce gravity
scheduling region as grenade/smoke control. It remains outside exact-C coverage.
At age zero, motion can remove the bomb, bounce with gravity 16, or settle into
age one; settling dry with zero speed sets collision flags 0x5012. Any non-pickup
contact clears horizontal velocity and speed, leaving vertical velocity intact.
Nonzero ages skip motion/contacts. Dry bombs emit gas at ages 1,17,33,49,65,81;
collision X/Z grow as age<<7 through 32, then become 4000, with height 4000.
Age increments before drawing; an entry age above 95 removes before drawing.
Wet bombs suppress gas/growth but still age and expire. Negative ages, signed
phase narrowing and gas-callback changes preserve the original behavior.

`check_sleeping_bombs.py` passes 77 launches (fourteen SDK traps), 432 controls
and 312 complete bouncing, submerged and contact-stopped lifecycle steps across
retail, rebuilt and independently linked C. All 1,600 existing private JP sleeping-
bomb records pass with actual MCD terrain and ballistic motion. Recorded state,
gas cues, collision flags/size and removal agree, supplemented by complete guarded
buffers, callback order, resource immutability and ABI. Real item/collision pools,
contact iteration and SDK normalization execute. World attachments, gas submission,
final drawing and audio remain boundaries; these checks are not ordinary play.
The shared launch expectation now parameterizes only the verified grenade/sleeping-
bomb differences; existing grenade ownership and lifecycle checks still pass.

Exact recovery is 360 C functions / 210,804 text bytes in 262 units, with 366
reviewed game inventory entries. Continue remaining game/engine projectile and
item paths, retaining all three bounce-controller matching boundaries on the list.
The complete multi-image goal remains active.

All thirteen image checks, 24 tool regression tests and 133-file Python lint/
format checks pass. Inventory remains 519 provisional game entries and 449 SDK
entries, with one conflicting extent, one gap, 37 unresolved call targets and
329 unresolved data-pointer targets; these are not a completion denominator.


Sleeping-bomb recovery was committed as `114f050` (Codex). FireActorPoisonDart
`800566ec`/428 now matches the normal profile in `src/game.exe/poison_dart_launch.c`.
It samples the part-eleven world pointer before registration, then copies the full
identity and position, normalizes/scales velocity by 700 with wrapped products,
and initializes zero gravity and owner. The explicit repeated gravity assignment
retains retail's stores. Actual trail allocation sets interval two, and an
actor-owned 400-unit collider uses flags 0x5008.

ControlPoisonDart `80056898`/632 has a complete behavior-checked draft. All body
instructions and local offsets match; its 104-byte frame differs from retail's
112-byte frame in the saved-register locations, stack adjustment and restoration.
This is the same unexplained eight-byte interval found in the blade controllers.
No unused arrays, padding or exceptional flags were introduced; the draft replaces
no retail text and remains outside exact coverage.

Control runs ballistic motion first. A negative result removes without shutting
down the trail. Otherwise its distance counter wraps upward by 700; landing, zero
speed or exceeding ModelDepthLimit<<4 removes and stops the trail without clearing
its payload pointer. Live darts clear coordinate flags but do not call DrawItem.
Projection uses velocity shifted by four, paired edges and signed depth/short
narrowing; depth >=1024 stops and clears the trail pointer. Contacts ignore the
owner and pickup class 0x200; other contacts remove/stop while retaining the
original continued-iteration behavior. No controller damage/poison callback was
invented; actor response belongs to the existing collision/damage path.

`check_poison_darts.py` passes 35 launches (three SDK traps), 304 controls and 69
lifetime/oldest-item recycling steps against retail, rebuilt and independent C.
All 1,524 retained private JP dart records pass construction and updates with
actual MCD terrain and ballistic motion; the original 1,600-input generator
excluded 76 undefined-read cases. Owned checks cover full effect/item ownership,
effect exhaustion/replacement, range overflow, projection thresholds, trail-ring
wrap, contacts, aliasing and callback-time mutations. Full guarded state, callback
order, resource immutability and ABI supplement recorded state/removal/water cues.
World points and final projection/presentation remain boundaries. The checks do
not establish ordinary play or rendered-trail accuracy.

Exact recovery is 361 C functions / 211,232 text bytes in 263 units, with 367
reviewed game entries. Continue fire arrows and the remaining game/engine item
paths, retaining the three trail-frame and three bounce-schedule boundaries.
The complete multi-image goal remains active.

All thirteen image checks, 24 tool tests and 134-file Python lint/format checks
pass. The inventory retains its previous unresolved extent, gap, call-target and
data-pointer boundaries.


Poison-dart recovery was committed as `fad6b46` (Codex). FireActorFireArrow
`80056b10`/1264 and ControlFireArrow `80057000`/1092 now match the normal
profile in `src/game.exe/fire_arrow_launch.c` and `fire_arrow_control.c`. Keeping
the guard's subtraction of 2000 after the square-root call preserves the distinct
compensation expressions; using the scalar call result again for collision
allocation recovers retail's register lifetime. Separating motion outcome from
projection depth resolves the controller's final register difference. No padding,
register pins or compiler exceptions are used.

Construction preserves cached world-point access, full identity/position copies,
normalized direction, gravity four and actor ownership. Missing terrain leaves
a stopped arrow but still creates collision, long-puff smoke and sound 52. Valid
launches cache the backward basis before changing ballistic velocity. Player
launches call the existing FindAimTarget, use target distance minus 500 clamped to
zero when present, and apply horizontal-speed compensation. Guard launches keep
the 2048 threshold, RNG mask 8191 and post-square-root subtraction of 2000. Negative
distance subtracts 100 from vertical velocity. Wrapped products/shifts, division
traps and vertical-basis cases remain intact. The collider is 400/200/400, owned
by the actor with flags 0x5049. Known smoke-kind enums are used in readable C.

The full controller preserves the nonzero-age blast branch: short-truncated
age<<9 extents, increment and removal at five without drawing. At age zero it
moves first, changes submerged arrows to the ordinary-arrow handler, and explodes
on dry landing/stopping with full-duration alert cause three. Submerged landing
removes the item but continues normalization, drawing, flame submission and the
rest of that tick. The flight basis is submitted to DrawItem before the subsequent
real UpdateModelPart rebuilds the item basis from its stored rotations. Flame
selection caches GameTick&3 before that update; smoke resamples the tick later.
Projection keeps signed depth, scale division/narrowing and the divide-by-zero
trap. Every non-pickup contact can emit another explosion and cause-two alert,
with collision/timer writes and callback resampling in retail order.

`check_fire_arrows.py` covers constructor/target/alias cases, control transitions,
RNG, SDK and division traps, sprite fields, callback mutations and complete dry/
submerged lifetimes. Actual item/collision ownership, alert publication, SDK math
and model updates run; owned cases supply motion, terrain, aim and projection
outcomes. All 505 Fire and 538 FirePlayer records from the existing private
`jp-ranged-oracle.jsonl` pass launch/update, RNG, state, cues, collision and removal
checks with real MCD terrain/motion. The capture generator deliberately stubs
model updates and leaves a collision index intact on removal. The latter permits
extra contact explosions after a submerged removal, first observed in record 61;
it is not behavior of the actual collision-removal helper. Captured comparison
preserves those two explicit boundaries. A second pass runs the same inputs with
real model updates and collision removal and compares full guarded state/callbacks
across retail, rebuilt and independently linked C. The records are not silently
rewritten or treated as ordinary-play evidence.

Exact recovery is 363 C functions / 213,588 text bytes in 265 units, with 369
reviewed game entries. Continue ordinary arrows, guns and remaining game/engine
item paths; older trail-frame and bounce-schedule drafts remain on the matching
list. The complete multi-image goal remains active.

The final owned suite passes 108 launch cases, 207 control cases (38 SDK/
division traps combined) and 32 complete lifecycle steps. All thirteen image
checks, 24 tool tests and 135-file Python lint/format checks pass. Inventory
remains 519 provisional game entries / 449 SDK entries, with the same unresolved
extent, gap, call-target and data-pointer boundaries.


Fire-arrow recovery was committed as `9c9443b` (Codex). SpawnArrow
`8005c304`/852, ControlArrow `8005c658`/1020 and ControlEmbeddedArrow
`8005ca54`/88 now match the normal profile in three readable C units. Reusing
cached payload ownership before the constructor's sentinel test and spelling
its collision-flag selection as branches preserves retail scheduling. No compiler
exceptions, padding or register pins were introduced.

Ordinary construction is ownerless, uses item 22/handler 16, and uses the signed
minimum distance sentinel to request item nine/handler seven instead. It copies
the full position, normalizes and scales by 400, sets gravity four, then applies
negative-distance or randomized long-range vertical compensation. The long-range
path changes the caller's distance word in place; both the 2048 threshold and the
mask 8191 remain exact. Its backward basis is normalized after compensation,
unlike actor fire-arrow construction. Collision setup resamples the sentinel,
uses 400/200/400 extents and retains null ownership. Input aliasing and callback
changes are checked, including differing model and collision flags when the
sentinel changes after the first test.

Flight moves first. Outside-map removal returns; landing/stopping clears collision
bits, switches to handler 17 and draws the same tick. Flying arrows normalize their
basis and draw before iterating contacts. Body contacts take priority, play sound
50, parent the arrow to the struck part and transpose its cached work matrix.
The saved flight basis has its first/third columns negated before SDK composition.
Local position becomes (0, clamped relative height, -200), yaw becomes 2048 and age
resets. The existing clamp uses wrapping subtraction, so extreme positive inputs
can select the lower bound. No generic clamp was substituted. Weapon contacts
preserve index ordering and flag gates for impact/sound 31 before removal; other
non-pickup contacts stop speed. Embedded control compares the old age against 150,
then increments with wrapping arithmetic and still draws after removing the item.

`check_arrows.py` passes 42 launches, 111 flight controls and nine embedded updates
(including eight SDK normalization traps), plus 532 complete lifetime/recycling
steps. Owned checks include body/weapon precedence, original-owner contacts,
multiple contacts, three cached rotations including saturated values, clamp edges,
distinct stale stack contents, callback changes, input aliases and 33 successive
launches through the 30-active-item limit. SDK TransposeMatrix leaves translation
words untouched; GsMulCoord2 reads them but the caller replaces all three output
translations before observing them. The fixture varies stale stack bytes and
checks that none escape. The bounded GTE model runs the actual SDK coordinate
composition instructions, including its split long-vector multiply.

All 1,013 ordinary-arrow rows from the existing private ranged oracle pass launch
and update state, RNG, cues, collider and removal checks with user MCD terrain and
actual ballistic motion. Captured collision disable retains the recorder's index;
a separate pass executes real disable/iteration/removal and compares full guarded
state and callbacks across retail, rebuilt and independently linked C. ABI and
terrain immutability also pass. These checks do not establish ordinary play or
rendered attachment accuracy. The existing cue conversion now also records impact
vectors, shared by arrow and upcoming gun replay.

Exact recovery is 366 C functions / 215,548 text bytes in 268 units, with 372
reviewed game entries. Continue gun launch/control and remaining game/engine item
paths. The older matching boundaries remain open; the complete multi-image goal
remains active.

All thirteen image checks, 24 tool tests and 136-file Python lint/format checks
pass. The fire-arrow owned cases and all 1,043 Fire/FirePlayer records pass again
after sharing impact-cue conversion. Inventory retains one conflicting extent,
one gap, 37 unresolved call targets and 329 unresolved data-pointer targets.


Ordinary arrows were committed as `72c3d29` (Codex). FireActorGun
`8005d1d4`/684 and ControlGun `8005d480`/364 now match the normal profile in
`src/game.exe/gun_launch.c` and `gun_control.c`. Each trace branch explicitly
handles its hit, retaining the distinct no-target fallback; GCC shares the
identical hit-copy tail as retail does. The direct trace arguments preserve
pointer lifetimes without a second cached local. No compiler exceptions or
padding were used.

Construction allocates first, caches world bone 11, plays muzzle sound 58, then
registers item 29/handler 22. It copies identity and all four position words,
normalizes direction, stores gravity/age zero and retains owner/target. A target
uses horizontal distance minus 600 clamped at zero and TraceItemAim with the
wrapped/narrowed (distance<<8)>>16 count. No target uses TraverseTerrainRay with
count -1 and a 16000-unit fallback. Either returned hit copies all four words and
clears distance; otherwise the endpoint advances by distance times direction,
with original multiply/shift order. Collision is 800/1200/800, actor-owned and
flagged 0x501d.

Control clears coordinate flags, increments age and tests the old value against
one. A nonzero collision contact counter selects iteration even if its mask is
empty; only body contacts play sound 50. With a zero counter, nonzero distance
queries the endpoint's surface height, then emits an impact with X/Z negated and
Y retained, sound 59 and unconditional half-duration cause-one alert. Removal
follows either branch. There is no draw or projectile-motion call. Complete
three-update lifetimes, wrapped ages, counter/mask disagreement, multiple bodies,
original-owner bodies, all four difficulties, cached source aliases and callbacks
are covered by owned cases.

`check_guns.py` passes 82 launches, 133 controls (15 SDK normalization traps) and
65 full lifetime/recycling steps. It uses actual item/collision ownership, SDK
normalization/horizontal distance and alert publication. Trace replies and terrain
are supplied only in the owned cases. All 544 Gun rows in the existing ranged
oracle pass with real terrain traversal, aimed tracing and surface queries,
including 279 untargeted and 265 targeted launches. Recorded zero-distance
endpoints number 203 untargeted and 174 targeted; the remaining 76/91 retain
nonzero distance. Captured launch/update states, RNG, impact/sound/alert cues,
collision flags/extents/owner and removal all agree. Full guarded state, ordered
callbacks, ABI and immutable MCD data agree across retail, rebuilt and independently
linked C. Full traversal can exceed the small helper instruction cap; the fixture
uses the recorder's two-million-instruction ceiling and additionally requires an
actual return and intact ABI. No record is accepted on timeout.

Fire-arrow expectations now also handle the already-verified half-duration alert
cause one, reused by guns; existing fire-arrow owned checks still pass. The
ordinary-arrow, fire-arrow and gun fixtures now cover all 2,600 saved ranged rows.
This is instruction evidence with bounded world/graphics/audio/effect callbacks,
not ordinary-play or rendered-gun validation.

Exact recovery is 368 C functions / 216,596 text bytes in 270 units, with 374
reviewed game entries. Continue invisibility, confusion, teleport and remaining
game/engine item paths. The existing private invisibility records and complete
constructor/controller exports are available for the next increment. The older
matching boundaries remain open; the complete multi-image goal remains active.

All thirteen image checks, 24 tool tests and 137-file Python lint/format checks
pass. Inventory retains the previous extent/gap and unresolved target boundaries.


Gun recovery was committed as `e60d633` (Codex). UseActorInvisibility
`800583f4`/188 and ControlInvisibility `800584b0`/1128 now match the normal
profile in two readable C units. Their shared word at `8008e974` is now named
ConcealmentMode, replacing provisional ScriptMode in existing C and drafts. It
remains a full 32-bit word. ItemObject.target is an actor/model union because the
constructor stores a model there; existing actor-target users remain byte-exact.
ScreenPoint fields retain unsigned packed loads, and indexed face access retains
the original addressing. No frame padding, register pins or compiler exceptions
were introduced.

Activation reads bone one before checking the mode, then allocates/registers
item 13/handler 13, copies the full cached world point, stores actor/model pointers,
creates the real trail and sets mode one. Control preserves short-circuit age
updates, removal when the old age exceeds 900 and continued execution after
cleanup. Face translucency begins at age 60, the trail stops and clears at 70,
and a normal activation is removed on update 902. Early drawing samples bones
11/5/14/8 around two effect-transform calls, truncates relative coordinates,
projects in 1/2/3/0 order, appends a trail edge and copies the quad template after
the trail callback. Signed depth shifts and unconditional submission remain exact.
Face work uses the owner's current model, not the constructor's cached model.

Cleanup does not return: clearing mode at age 60 removes the item, then the same
call renders and enables translucency/mode two again. Early null trail pointers
are also dereferenced without a guard. The fixture stops at the actual null+0xc6
index read and compares partial state and callback order; it does not turn that
path into a successful controller return. Age overflow, negative face counts,
texture-bit preservation, callback changes, root arithmetic and effect/item pool
recycling are covered.

`check_invisibility.py` passes 26 launches, 191 controls (24 explicit invalid
null-trail reads) and 2,111 lifetime/recycling steps across retail, rebuilt and
independently linked C. All 1,200 existing JP invisibility records pass captured
activation/update state, mode, face flags and removal checks. The original
recorder makes trail updates no-ops and leaves projection outputs unwritten;
that captured pass retains those boundaries. A separate pass uses real trail
updates and bounded written projection results: 861 inputs return and 339 reach
the original invalid null-trail read, with identical guarded state/callbacks in
all three builds. Return paths additionally preserve the ABI. These fixtures
are not ordinary-play or rendered-translucency evidence.

Exact recovery is 370 C functions / 217,912 text bytes in 272 units, with 376
reviewed game entries. Continue confusion powder, teleport and remaining game/
engine item paths. The older matching and inventory boundaries remain open;
the complete multi-image goal remains active.

All thirteen image checks, 24 tool tests and 138-file Python lint/format checks
pass. Inventory retains one conflicting extent, one gap, 37 unresolved call
targets and 329 unresolved data-pointer targets.


Invisibility recovery was committed as `ae1b288` (Codex).
UseActorConfusionPowder `80058918`/376 and ControlConfusionPowder
`80058a90`/80 now match the normal profile in `src/game.exe/confusion_powder.c`.
The straightforward constructor/controller match without compiler exceptions,
padding or register pins.

Construction allocates before reading bone two, registers item 14/handler 11,
copies all four cached world-point words and stores the actor owner. It queries
surface height in mode one before moving the collision volume forward by the
signed move-vector components shifted right three. The height is retained even
when it is the missing-terrain sentinel; no refund/removal branch is added.
Collision extents remain 1500/4000/1500, actor-owned with flags 0x500e. Particle
emission uses the original cached world-point pointer and resamples actor yaw,
so it is distinct from the offset collider and observes intervening callback
changes. No identity copy or explicit age initialization is added. The controller
postincrements age, disables collision and removes when the old age exceeds 30:
a normal activation lasts through update 31 and is removed on update 32.

`check_confusion_powder.py` passes 112 launches, 42 controls and 68 complete
lifetime/recycling steps across retail, rebuilt and independent C. Checks include
missing/wet terrain replies, full signed yaw range, position overflow, age wrap,
disabled/end-of-table colliders, cached-source mutation, post-expiry reuse and
33 allocations through the 30-active-item limit. Actual pool ownership, collision
allocation/removal and SDK trigonometry execute. All 1,000 existing JP powder
records pass with user MCD terrain, matching launch/update state, particle cues,
collision dimensions/flags/owner and expiry. Full guarded state, callback order,
ABI and terrain immutability also agree. The recorder stubs collision removal;
its saved fields agree with the real helper, which runs throughout this fixture.
World attachment and particle emission remain bounded; these checks do not claim
ordinary play, guard reactions or rendered particles.

Exact recovery is 372 C functions / 218,368 text bytes in 273 units, with 378
reviewed game entries. Continue teleport targeting/placement/lifetime and the
remaining game/engine paths. The neighboring `80058ae0` function is map-overlay
drawing rather than another powder controller; its readable recovery remains
open. Older matching and inventory boundaries remain open as well, and the
complete multi-image goal remains active.

All thirteen image checks, 24 tool tests and 139-file Python lint/format checks
pass. Inventory retains the same one conflicting extent, one gap, 37 unresolved
call targets and 329 unresolved data-pointer targets.


Confusion powder was committed as `821b9df` (Codex). UseActorTeleport
`800594dc`/276, FindTeleportTarget `800595f0`/468 and ControlTeleport
`800597c4`/368 now match the normal profile in three readable C units.
The target query uses a coordinate vector, preserving its stack stores and
subsequent actor-pointer reloads; updating best distance before the saved actor
retains original scheduling. The controller's nested target/owner checks retain
the shared cleanup call. No padding, register pins or compiler exceptions are used.

Activation allocates/registers item 16/handler 15, obtains bone one, copies
identity and the full world point, then replaces Y with the actor's first stored
foot-point Y at offset 0x124. This is not terrain.floor at 0x10c. It stores the
owner and searches within 16000; paper variant two or three is emitted on the
current PlayerActor, which can differ from the item owner. The failed-target
branch clears the target again after the paper callback; the successful branch
retains callback changes. No collision allocation or explicit age reset is added.

Selection excludes owner/player, missing 0x100000 or present bit eight, state 11,
and kind high nibbles zero/0x10/0x60. It accepts vertical distance exactly 4000,
retains wrapping subtraction and abs(INT_MIN), and passes the wrapped sum of
three squared components directly to the real SDK square root. Ties keep the
first actor, count is resampled each iteration, and a winning table pointer is
resampled after square root. Health and state 10 do not independently exclude an
otherwise eligible actor. The final signed absolute-range bound remains exact.

Control removes immediately without aging for a missing target or owner bit
0x80000. Otherwise it preincrements age and acts only on equality with 96.
The destination is target position minus its forward move vector shifted right
two. Mode-one terrain lookup checks existence only: successful moves retain
relative target height rather than the returned ground height. Position writes
remain sequential and resample owner/target pointers after terrain, preserving
aliases. Success sets the full camera word to 21 and copies the target's current
yaw; either terrain outcome then removes the item. Ages already past 96 continue
until wrapping back to that value unless canceled.

`check_teleport.py` passes 203 target cases, 29 launches, 154 controls and 282
complete lifetime/recycling steps across retail, rebuilt and independently linked
C. Checks include exclusions/ties, wrapped products/abs/ages, count/table mutation,
source-pointer aliases, distinct paper recipients, foot-point extremes, callback
changes, complete successful/failed/canceled lifetimes and 33 successive launches.
All 1,600 existing JP target-selection records and 600 update records pass; the
latter execute actual MCD terrain queries. Captured target/state/yaw/camera/removal
checks supplement full guarded state, ordered callbacks, ABI and resource
immutability. The old update recorder stubs RemoveItem; its saved fields agree
with actual ownership removal, which runs here. Constructor paper and world
attachment remain bounded and do not establish ordinary play or rendered effects.

Exact recovery is 375 C functions / 219,480 text bytes in 276 units, with 381
reviewed game entries. Continue fire-breath/blast and remaining game/engine item
paths. Older nonmatching controllers and inventory boundaries remain open; the
complete multi-image goal remains active.

All thirteen image checks, 24 tool tests and 140-file Python lint/format checks
pass. Inventory retains the previous one conflicting extent, one gap, 37
unresolved call targets and 329 unresolved data-pointer targets.


Teleport recovery was committed as `07b27cc` (Codex). UseActorFireBreath
`80059934`/256, ControlFireBreath `80059a34`/520, SpawnFireBlast
`800564f4`/324 and ControlFireBlast `80056638`/180 now match the normal profile
in `fire_breath.c` and `fire_blast.c`. The breath constructor's original return
register contains its payload pointer; its previously provisional void declaration
now reflects that return. Existing actor-item callers still match. Explicit phase
calculation before direction sampling and separate relative-vector/position
operations preserve retail scheduling, without padding or compiler exceptions.

Breath activation allocates before reading bone one, registers item 17/handler 12,
copies the full cached world point and owner, queries mode-one terrain, then
advances by forward direction shifted right three. Missing terrain is retained.
It does not allocate collision or copy identity. Control increments age before
testing the old value against 16; a normal item emits at new ages 3/7/11/15 and
is removed on update 17. Each wave makes three real child items at yaw offsets
0/-682/+682, re-reading owner, yaw and origin around each call. The cached phase
sets vertical offsets 1024/0/-1024/-2048 and plays sound 51 only for phase zero.
Wrapped negative ages and post-callback changes preserve those cached decisions.
The local VECTOR's fourth word is untouched by direction calculation and copied
into each child; the fixture varies its stale stack value instead of zeroing it.

A blast registers item six/handler 23, copies identity and all four source words,
stores its owner, publishes unconditional cause-two alert and emits explosion
variant two. Its collision begins at 400 on all axes with owner and flags 0x5106.
Control preincrements age and writes short-truncated age<<9 extents before testing
age>3, then disables/removes. Normal blasts therefore last four updates. Source
aliasing with allocation/identity writes, callback changes, negative collision
indices and wrapping extent/age behavior remain exact.

`check_fire_breath.py` passes 35 launches, 83 breath controls, 40 blast spawns,
50 growth cases and 163 lifetime/recycling steps across retail, rebuilt and
independently linked C. Actual child allocation/registration, collision ownership,
alert publication and SDK trigonometry execute. The owned forward-list schedule
includes newly appended children in the same tick, as UpdateItems does: twelve
blasts and one sound are emitted, breath ends on tick 17 and the final children
end on tick 18. This schedule isolates the item list and does not execute the
surrounding map-exploration/presentation work in UpdateItems. Repeated launches
and a full 30-item pool also pass: a child can recycle its own parent, and the
remaining emissions then read the reused payload. That retail behavior is retained.

All 600 existing JP fire-breath and 120 fire-blast records pass. Breath launch
uses real MCD terrain. The captured pass keeps the recorder's no-op child-spawn
boundary; another pass starts from the same inputs and constructs actual child
items, comparing complete guarded state and callbacks across all three builds.
Both match the captured parent state, blast positions, sound and expiry. Blast
records additionally verify dimensions, flags, owner and growth. ABI and terrain
immutability pass. World attachment and final explosion emission remain boundaries;
these fixtures do not prove ordinary play or rendered fire.

The shared fire-arrow alert expectation now accepts a position argument for child
items while preserving its existing default. The fire-arrow owned suite passes
again (108 launches, 207 controls, 38 SDK/division traps and 32 lifecycle steps).
Exact recovery is 379 C functions / 220,760 text bytes in 278 units, with 385
reviewed game entries. Continue the remaining item/projectile and game/engine
paths, including the outstanding bounce/trail code-generation differences. The
multi-image goal remains active.

All thirteen image checks, 24 tool tests and 141-file Python lint/format checks
pass. Inventory retains one conflicting extent, one gap, 37 unresolved call
targets and 329 unresolved data-pointer targets. Next concrete item paths are
SpawnSpitProjectile (`8005cf1c`) and its cloud-expansion controller (`8005d070`),
followed by the ownerless returning projectile at `8005caf0`/`8005cd40`; their
private exports are present, but identities/callers and saved evidence still need
review before naming the latter.


Fire-breath recovery was committed as `d427e70` (Codex). `status_cloud.c` now
recovers SpawnSmokeTrap `8005ce94`/68, SpawnPoisonCloud `8005ced8`/68,
SpawnSpitProjectile `8005cf1c`/340 and ControlStatusCloud `8005d070`/356,
all matching the normal compiler profile. The poison wrapper was absent from
private Ghidra exports but present as a provisional spim entry; its full boundary
is now reviewed. It has no incoming direct calls or data pointers in the current
GAME.EXE inventory, so its in-game use is not established. The name follows its
0x501c collision type and the recovered actor poison response.

The shared constructor registers item 25/handler 20, clears owner before copying
identity and the full source position, clears state, and copies all four direction
words including the velocity pad. It creates a 40/20/40 collider with null owner
and flags 0x5012. Wrappers retain the payload return and replace flags with 0x500a
or 0x501c. Existing actor spit code assigns the collision owner after construction.
The controller clears coordinate validity, preincrements signed age and removes
at age >=81. Normally it emits once at age one: collision kinds 10/28/other select
smoke variants 2/1/0. Negative wrapped ages with low six bits equal to one also
emit when below 20. Age is resampled after emission; ages 33..64 grow X/Z by age
shifted six and set Y=4000. Later ages retain the last 4096/4000/4096 dimensions.
Nested signed bounds, separate effect-call branches and the existing setVector
macro preserve retail scheduling without special compiler settings.

`check_status_cloud.py` passes 58 launches, 223 controls and 348 complete lifetime/
recycling steps across retail, rebuilt and independently linked C. Actual pool
allocation/registration/removal and collision setup/disable execute. Full guarded
state and callbacks cover source aliases, complete vector copies, age wrapping,
negative/last collision indices, callback changes and all three constructors.
All 24 existing JP cloud records, containing 1,944 sequential updates, agree on
flags, expansion, emissions and expiry. Their captured collision stubs are replaced
with actual ownership operations while preserving the recorded fields. Final
SpawnDispersingSmoke emission remains a boundary and has separate existing effect
checks; these fixtures do not establish ordinary play or rendered clouds.

Exact recovery is 383 C functions / 221,592 text bytes in 279 units, with 389
reviewed game entries. Inventory remains at 519 provisional game entries, one
conflicting extent, one gap, 37 unresolved call targets and 329 unresolved data
pointers. Continue with the returning spear trap at `8005caf0`/`8005cd40`, then
remaining game/engine paths and unresolved code-generation differences. The
complete multi-image goal remains active.

All thirteen image checks, 24 tool tests and 142-file Python lint/format checks
pass for the status-cloud increment.


Cloud recovery was committed as `577ce68` (Codex). `spear_trap.c` now recovers
SpawnSpearTrap `8005caf0`/592 and ControlSpearTrap `8005cd40`/340, matching the
normal compiler profile. Constructor shape follows the already recovered T2
arrow basis, with all changed instructions verified: item 24/handler 18, full
position copy, normalized direction scaled to 400, zero gravity/owner, normalized
backward/side/up matrix columns, 400/200/400 collision and flags 0x5016. It does
not copy identity. The direction's fourth word has no aiming role. Vertical and
zero/overflow normalization preserve the retail SDK behavior.

Control increments age, testing the old value <=4 for the first movement phase.
It pauses through age 34, reverses X/Z/Y at age 35, moves at ages 36..39, and
removes at age 40. Motion return codes are ignored. Signed age wrap and callback
changes retain cached decisions. Drawing and contact handling continue after
removal. A body contact emits sound 50 and disables collision without removing
the item; actual disable sets the part's index to -1, ending further contacts.
The setVector macro and structured branches reproduce the retail instruction
ordering without forced registers, padding or compiler exceptions.

`check_spear_traps.py` passes 28 launches, 151 controls (including three matching
SDK normalization traps) and 117 complete lifetime/recycling steps across retail,
rebuilt and independently linked C. Actual item/collision ownership, contact
iteration and SDK math execute. Cases cover full position words, source aliases,
vertical/overflow vectors, negative/wrapped ages, ignored motion results, callback
resampling, body/nonbody contacts and repeated launches with varying directions.

All 300 existing JP spear records pass with real terrain and ballistic motion.
They match launch/update state, matrix, collision, sounds and expiry. The captured
pass reproduces the old recorder's disable boundary that retains the collider
index; a separate actual-helper pass starts from the same launch snapshot. Nine
rows expire while a body contact is present: only the captured boundary permits
the extra post-removal sound 50. The actual helper clears the index and suppresses
it. This exact, bounded difference is asserted rather than accepted generically.
Three sampled launch states also run all 40 updates with real terrain (120 more
steps). Complete guarded state, ordered callbacks, ABI and terrain immutability
agree across all three code versions. Drawing and sound remain boundaries; no
ordinary-play or rendered-trap claim is made.

Exact recovery is 385 C functions / 222,524 text bytes in 280 units, with 391
reviewed game entries. Inventory remains 519 provisional game entries, one
conflicting extent, one gap, 37 unresolved call targets and 329 unresolved data
pointers. Continue remaining game/engine paths: the adjacent actor-relative voice
wrapper `8005d5ec`/76 and spatial voice routine `8005d638`/340 are candidates;
review existing audio coverage/callers before assigning names. Outstanding
bounce/trail/controller code-generation differences remain open. The complete
multi-image goal remains active, and the other twelve images still have zero C
recovery despite exact rebuilds from preserved bytes.

All thirteen image checks, 24 tool tests and 143-file Python lint/format checks
pass for the spear-trap increment.


Spear-trap recovery was committed as `19ef1f1` (Codex). The adjacent voice pair
is now recovered in `actor_audio_relative.c`: PlayActorVoiceRelativeTo
`8005d5ec`/76 and PlayActorSoundRelativeTo `8005d638`/340, exact with the normal
profile. Their two incoming callers are the resurrection controller. Voice IDs
are signed shorts; IDs below 16 are ORed with the actor's byte bank shifted four.
The actor's position and supplied reference are forwarded unchanged.

Spatial audio requires CameraActor. A null source or pointer identity with that
actor's position bypasses distance and uses centered volume 127, without reading
the reference. Otherwise delta is source minus the supplied reference, with full
wrapped XYZ squared distance and no ordinary spatial helper's per-axis gates.
SDK square root shifted four is rejected at >=ModelDepthLimit; accepted distance
sets linear attenuation. Pan uses cached delta X/Z and the camera actor/yaw
resampled after ratan2. Signed shifts, packed parameters, source arithmetic and
INT_MIN SDK division traps remain exact. The current camera is still relevant
even when the reference point belongs to the resurrection object.

`check_relative_audio.py` passes 180 voice forwards, 195 spatial/dispatch cases
and two matching SDK traps across retail, rebuilt and independent C. Real SDK
math and recovered PlaySoundEffect execute, with SPU calls bounded. It checks
pointer bypasses, separate camera/reference positions, absent camera, vertical
and overflowing distances, age/cooldown state via playback, bank truncation,
callback changes and full guarded state/ABI. The existing 8,000-operation audio
sequence also passes with 1,392 equivalent camera-relative spatial calls adapted
to the new entry. Other calls preserve the existing entry. This is explicitly an
adapted playback replay, not captured resurrection-audio evidence. The shared
replayer now compares guarded snapshots for every supplied build, including the
independently linked C, rather than only its first two machines.

Exact recovery is 387 C functions / 222,940 text bytes in 281 units, with 393
reviewed game entries. Continue the actual resurrection constructor `8005a21c`
and controller `8005a5f0`, now identified through their voice calls and existing
`resurrection.rs`/`jp-resurrection-oracle.jsonl` evidence. Their gameplay/reentry
state, marker selection, actor-face flags and streaming boundary need recovery.
The complete multi-image goal remains active.

All thirteen image checks, 24 tool tests and 144-file Python lint/format checks
pass. Inventory retains one conflicting extent, one gap, 37 unresolved calls
and 329 unresolved data pointers.


Relative-audio recovery was committed as `abf149c` (Codex). `resurrection.c` now
recovers ResurrectActor `8005a21c`/980 and ControlResurrection `8005a5f0`/1020,
exact under the normal profile with the three observed GP globals. The constructor
returns its payload; the provisional void declaration is corrected and existing
actor-damage callers still match. New named state includes the return position,
voice/return clocks and CameraSnap. The latter's smoothing-bypass behavior is
supported by `8005f294` and `80061a1c`, rather than inferred solely from revival.

Construction raises health to max only when lower, clears status bits 0xf00 and
selects the nearest of five nonnull markers using wrapped X/Z differences shifted
right eight and unsigned squared-distance comparison. Ties retain the first;
no marker uses actor home. Selection precedes registration, while coordinates
are re-read after it. The item registers 20/21, copies identity/full source point,
lowers Y by 600, sets yaw and updates its model. It stores upward smoke velocity,
owner/attacker, age zero and alternate-layout state, then copies the selected
return point into actor position/previous XYZ with sequential pointer reloads.
RNG chooses roll +/-341 and step +/-45. The second model update, sound 52,
camera mode 22 and terrain query retain their exact order. Missing terrain keeps
the decoy Y. Actor faces receive 0x60, concealment becomes three, and current
actor/rotation/motion globals are bound to PlayerActor before action (0,1).
Neither shared clock is reset by construction.

The nonnegative phase enforces at least signed max-health/2, pins the actor at the
return point and advances the attacker voice clock only when an attacker exists.
Every sixteenth such opportunity consumes one RNG draw and emits voice nine only
when its low two bits are zero. Age increments after that boundary. The decoy
advances Y by 60 toward the floor, then adds the short roll step while abs(roll)<796.
Age 15 emits smoke; ages 46..108 fade using the low age halfword. Age >=109 starts
the negative phase, clears actor face bits/alternate layout, requests camera snap,
resets the return clock and draws full fade. The negative wait increments only
for mission-status three/four or idle streaming with XA state -1; it continues
pinning actor position and scheduling voices until that clock reaches 15. Fade-out
uses short-truncated age*4+255, then ages by -2. Old age<-63 clears concealment,
removes the item and resets voice ticks, but still decrements age and draws.
Signed wraps and post-callback resampling are preserved.

`check_resurrection.py` passes 65 launches, 334 controls and 705 complete lifetime/
recycling steps across retail, rebuilt and independent C. Actual item ownership,
RNG and model rotation run. Owned cases cover marker ties/extremes, aliases,
health edges, signed face counts, roll/floor limits, clock wrap, callback changes,
ready/delayed streaming and 33 successive launches. Normal readiness expires on
update 156; the deliberate twenty-update delay expires on update 176. Both
attacker/no-attacker schedules emit one smoke and draw after final removal.

All 1,000 existing JP resurrection records, containing 18,857 control updates
and 105 voice events, pass with actual MCD terrain. Saved transforms, return
position/clocks, health/flags, RNG, fade/voice/smoke and expiry supplement full
guarded state, ordered callbacks, ABI and terrain immutability. Actual removal
replaces the recorder's stub without changing saved outcomes. Action changes,
DrawItem, fade rendering and final voice/smoke emission remain bounded, with
separate existing helper checks; this does not prove ordinary play or rendering.

Exact recovery is 389 C functions / 224,940 text bytes in 282 units, with 395
reviewed game entries. Inventory still has 519 provisional game entries, one
conflicting extent, one gap, 37 unresolved calls and 329 unresolved data pointers.
The next concrete game/engine path is GetTerrainEffect `8005e1b8`/1696, which
activates map-object/trap actions from surface probes. Its 5,000 existing surface
records in `jp-objects-oracle.jsonl` are available; UpdateMapObjectActions
`8005d78c` and FindMapObjectAction `8005e110` are already recovered, so reuse
those implementations and fixtures. Older bounce/trail/controller discrepancies
remain open. The complete multi-image goal remains active.

All thirteen image checks, 24 tool tests and 145-file Python lint/format checks
pass for the resurrection increment.


Resurrection recovery was committed as `01b34be` (Codex). GetTerrainEffect
`8005e1b8`/1696 now matches in `terrain_effect.c`, including its 22-entry/88-byte
switch table at `80013008`. Signed short index/target temporaries, target sampling
before activation and explicit negation after shifting retain retail scheduling
under the normal profile. TerrainEffectsDisabled names the short gate at
`8008e9a0`; its broader writer/lifecycle is not established by this increment.

Surface material must have kind 0x400 and its low-byte index must be below the
signed action count. Kind -1 rejects. Kind 19 bypasses subsequent actor/height
gates and, for a dead camera actor, sets camera mode 19 and alternate layout.
Other kinds require positive health and either camera ownership or flag 0x100000.
Height gates preserve exact-plane equality or inclusive signed bounds of the
wrapped floor-plus-height interval. Door kinds 0..3 reject active/missing models
and replace state with 0x8000. Collapse kinds 6/7 preserve low timer bits and give
camera actors ownership even when already active. Kind 9 queries terrain before
activation, replaces the node material with the action-count low byte, and derives
rock steps by shifting trig results before negating/scaling; target offset is
cached while action/object bases and yaw are re-read around calls.

Kinds 10/11 emit sound 63 and launch spears; 12/13 emit sound 61 and aim arrows
at actor position minus signed-height/2; 14/15 launch smoke without a sound.
Angle scaling, signed shifts, wrapping, full position copies, cached return kind
and post-callback pointer resampling remain intact. The local direction's fourth
word is untouched: it can select fire/arc/RNG-assisted aiming in SpawnArrow and
is copied by smoke construction. It is deliberately not initialized to zero.

`check_terrain_effect.py` passes 638 owned activation cases across retail, rebuilt
and independently linked C, covering gates, signed counts/indices/heights, wrapped
intervals, all switch kinds, target models, callbacks and complete guarded state.
Thirty integration sequences execute actual arrow/spear/cloud construction,
collision ownership, SDK math, RNG, the full 151/301-update action cooldown and a
second launch: sixty actual projectiles total. The fourth stack word is explicitly
seeded with INT_MIN/-1/0/2049/8000 before each activation; unrelated dispatcher
scratch-stack writes are not treated as persistent surface state.

All 5,000 saved JP surface records in `jp-objects-oracle.jsonl` pass on all three
builds, including object/action/node changes, return codes, background state and
ordered sound/shoot events. The recorder's terrain replies and shot boundaries
are reproduced; its saved shot vectors contain XYZ only. Separate integration
checks execute actual constructors and validate the fourth word. Sound and terrain
replies remain bounded; these checks do not establish ordinary play or rendering.

Exact recovery is 390 C functions / 226,636 text bytes in 283 units, with 1,790
C rodata bytes and 396 reviewed game entries. Continue game/engine recovery: the
adjacent actor-facing slope query `8005e858`/304 and camera obstruction dispatcher
`8005e988`/1164 are candidates; review their callers, existing PC implementation
and saved evidence before naming/recovering them. Older bounce/trail/controller
code-generation differences and inventory boundaries remain open. The complete
multi-image goal remains active; other twelve images still have zero C recovery.

All thirteen image checks, 24 tool tests and 146-file Python lint/format checks
pass. Inventory retains 519 provisional game entries, one conflicting extent,
one gap, 37 unresolved calls and 329 unresolved data pointers. Existing
`camera-oracle.py`, `camera-view-oracle.py` and their saved JP JSONL records are
available in the same private campaign directory for the next camera work.


Terrain-effect recovery was committed as `9b8119c` (Codex). The next camera
terrain helpers now match in `camera_terrain.c`: GetActorTerrainPitch
`8005e858`/304 and PushCameraFromWalls `8005e988`/1164, plus the latter's
64-byte table at `80013060`. T1 CAMERA.C's pitch and wall-push helpers provide
algorithm context; T2 substitutes fresh mode-three terrain queries and a distinct
eight-direction traversal policy. No compiler exceptions or padding are used.
Reusing the corner-clearance temporary for the final X table coefficient retains
the original signed-short conversions and register allocation.

Pitch samples yaw separately for sine/cosine and divides their negated values by
16 toward zero. It clears TerrainCurrentNode before each mode-three height query,
re-reads actor position after the first query, rejects missing terrain and wrapped
height deltas below -699, then clamps SDK atan2(delta,256) to +/-341. A missing
first height still follows the two trigonometry calls. These details differ from
T1's direct interpolation of the actor's cached terrain node.

Wall avoidance copies the full source position and its 16-entry push table onto
the stack. Four 200-unit cardinal directions traverse with count twelve, clearing
TerrainCurrentNode each time. Each returned hit is compared against the live
position using margin+200 arithmetic in source order. Cardinal masks divisible
by five (0/5/10/15) run all four diagonal probes, using clearance 600 at margin<=500
and 1000 otherwise; a hit near either axis sets that corner's two bits. The final
signed table pair scales the original full-width margin into X/Z only. Y/pad are
preserved. The origin snapshot stays fixed while the live point can change at
callbacks; the current terrain node after the final query is retained.

`check_camera_terrain.py` passes 72 owned pitch and 267 wall-push cases on retail,
rebuilt and independently linked C. Cases cover missing heights, -700/-699 and
angle-clamp boundaries, division rounding, coordinate/height overflow, separate
yaw/position reloads, every cardinal mask, corner combinations, margin thresholds,
negative/full-width margins, aliasing hit pointers and callback changes. Full owned
state, query sequence, cache resets and saved-register/stack ABI are checked.

The fixture reuses the private camera recorder's bounded GTE behavior and existing
terrain loader, then exercises the new helpers from the original complete camera
update. All 5,520 saved JP camera updates pass with actual MCD terrain and SDK
math: 343 pitch calls and 4,214 wall-push calls. Saved eye/look/roll, modes, aiming,
smoothing/history, water flag, RNG and terrain cursors agree, supplemented by
complete guarded state, ordered callbacks and immutable-map checks. World-space
root attachment, underwater presentation and final view submission retain the
recorder's boundaries. The rest of the camera dispatcher is still original code;
this is integration evidence for the recovered helpers, not complete camera C
coverage or ordinary-play/rendering validation.

Exact recovery is 392 C functions / 228,104 text bytes in 284 units, plus 1,854
C rodata bytes, with 398 reviewed game entries. Continue with the camera smoothing
pair `8005f094`/512 and `8005f294`/676. T1 MakeDifSub/MakeDif, T2's existing
VectorCosineS, PC camera smoothing and these full-camera records supply references.
Preserve short-truncated deltas, source division/traps, snap==1 specifically and
temporary mode/action-specific smoothing changes. The complete multi-image goal
remains active; the other twelve images still have zero C recovery.

The adapted GTE hook also passes all 2,000 existing JP SDK view-matrix records,
including complete guarded matrix storage and input preservation on all three
builds. This checks the recorder adapter, not additional recovered SDK code.
All thirteen image checks, 24 tool tests and 147-file Python lint/format checks
pass. Inventory retains 519 provisional game entries, one conflicting extent,
one gap, 37 unresolved calls and 329 unresolved data pointers.


Camera terrain recovery was committed as `e118c18` (Codex). The adjacent smoothing
pair now matches in `camera_smoothing.c`: SmoothCameraVector `8005f094`/512 and
MakeCameraDifference `8005f294`/676. Normal compilation and the three verified GP
externs reproduce all 1,188 bytes. T1 MakeDifSub/MakeDif and the existing T2 PC
camera provide algorithm/layout context; the original T2 instructions and callers
establish the differences. CameraSmoothing has three shorts and an SVECTOR at +6;
its fourteen-byte value is separate from alignment between the two retail globals.

The vector helper captures full-width coordinate deltas before GetVectorLength,
then narrows the movement vector to signed shorts. Zero length clears XYZ only and
retains smoothing history. Otherwise the cached length/shift cap precedes cosine;
speed/acceleration are sampled afterward. Wrapped products, signed division toward
zero, variable-shift masking and speed truncation are retained. Output uses the
full calculated speed even though stored speed is short. XYZ writes precede history
updates, and pad words are untouched. Compiler-emitted signed division checks stay.

The dispatcher snaps only for CameraSnap==1 and does not clear that flag (unlike
T1). It smooths look before eye. Mode 2 temporarily uses eye shift 3; mode 4/action
0x211 uses 1; both restore 4. Mode 1/action 0x104 uses look/eye shifts 1/2 and
acceleration 24, then restores shifts 2/4 and acceleration 14. Mode 14 replaces
look Y with half the wrapped target/source difference using arithmetic shift before
smoothing the eye. Each view triple occupies twelve bytes within GsRVIEW2; vector
helpers do not access the overlapping fourth word. Roll and parent are preserved.

`check_camera_smoothing.py` reuses the existing camera/GTE adapter and owned-state
fixture. Retail, rebuilt and independently linked C pass 416 actual-math vectors,
283 supplied-math boundaries, three component overflow traps and 232 dispatcher
mode/alias cases. Coverage includes full-width/sub-short deltas, masked shifts,
negative/extreme speed and acceleration, cache/reload ordering across calls,
mutated local deltas, overlapping inputs/outputs/history and non-boolean snap.
Guards, ordered calls and returning ABI are checked; trap cases check partial
writes and the selected BREAK 6 without requiring an epilogue after the exception.
Supplied negative lengths deliberately expose compiler division guards and do not
claim such a length is returned during normal camera play.

All 5,520 saved JP camera updates pass again, executing 1,601 view-difference calls
and 1,756 vector-smoothing calls. Real terrain, geometry and SDK math execute with
the recovered helpers. Saved camera/history/smoothing/RNG/terrain state, complete
guarded memory, ordered callbacks and map immutability agree on all three builds.
The existing recorder's world-root, underwater and final-view boundaries remain;
other camera bodies still use preserved instructions. This does not prove rendering
or ordinary-input play, or count unrecovered dispatcher/SDK code as C.

Exact recovery is 394 C functions / 229,292 text bytes in 285 units, with 1,854
C rodata bytes and 400 reviewed game entries. All thirteen images remain exact;
24 tool tests and 148-file Python lint/format checks pass. Inventory remains at
519 provisional game entries, one conflicting extent, one gap, 37 unresolved calls
and 329 unresolved data pointers. Other twelve images still have zero C recovery.

Continue game/engine camera recovery with `8005f538`/1308 (four endpoint transforms,
stealth-target/world-root origins and ordinary slope offsets) and `8005fa54`/1320
(ceiling/terrain clipping and the 34-sample camera ray). Existing T2 geometry.rs,
private exports, both callers `8005ff7c`/`800608f0` and the full-camera replay are
available. The transform's scratchpad matrix and repeated actor/target reads need
preserving; the clipping export elides unreachable compiler divide checks, so
review original instructions. The complete multi-image goal remains active.


Camera smoothing was committed as `ca841e5` (Codex). ClipCameraRay
`8005fa54`/1320 now matches in `camera_clip.c`. Reusing the ceiling-probe limit
for the returned travel fraction retains the retail signed loop entry and register
allocation. A cached pre-adjustment Y for sequences 94/96 retains the original
addition order. No special compiler flags, padding or register pins are used.

Clipping snapshots the camera actor's full position, queries an initial floor at
Y-10, then tries 21 ceiling probes (31 for sequences 58/94/96/189), stepping Y by
-200. Every probe re-reads mode, material and the relevant sequence/node fields.
Mode 13 accepts material bits 0x300; other modes use 0x100. A lower returned height
raises the far endpoint's lower Y bound by 1000, or by 2500 for specific deep-node
sequence cases; the raw node thresholds are -2500 and -600. The initial query and
first loop query deliberately repeat the same position. A missing initial floor
skips ceiling adjustment; later missing heights can satisfy the lower-height gate.

The ray step truncates each far-minus-near coordinate to short before shifting by
five. It backs up near by one step, except Y in mode 15, then probes up to 34 points.
Missing terrain selects the current point including its fourth word; otherwise the
full far vector is copied and the fraction is 4096. Clipped output backs up X/Z
by step*(400/length) and Y by step*(200/length), dividing before multiplication.
The zero-length fallback is exactly one. The second length uses the short-truncated
step shifted back by five; the returned fraction keeps wrapped length<<12 and
signed division. All compiler division checks, including unreachable constant-
numerator checks omitted by the private export, remain byte-exact.

`check_camera_clip.py` passes 790 owned cases on retail, rebuilt and independent C:
mode/material/sequence and raw-node thresholds, last ceiling probes, all ray miss
positions plus an unobstructed ray, zero/sub-step/short/full-width differences,
negative rounding, complete vector copies, overlapping inputs/outputs, callback
changes and exceptional length replies. State guards, cache/query order, return
fraction and returning ABI agree. The final overflow trap is checked with partial
writes; its supplied negative length is not claimed as a normal gameplay result.

All 5,520 existing full-camera records pass with actual MCD terrain and SDK math,
including 2,369 clipping calls. Saved camera, smoothing, RNG and terrain state,
complete guarded memory, call order and immutable map data agree across retail,
rebuilt and independently linked clipping C. Existing world-root, underwater and
view-submission boundaries remain; this does not establish rendered or ordinary
mission play.

TransformCameraEndpoints `8005f538`/1308 is preserved in
`nonmatching/game.exe/camera_endpoints.c`. Its 327 instructions differ in exactly
33 stack-related instructions: frame 64 versus retail 80 bytes, flags at sp+16
versus sp+32, and corresponding saved-register/argument offsets. All other
instructions, branch destinations and registers match. The unused sixteen-byte
retail extent is unresolved. A vector-local experiment introduces extra loads and
stores; adding unused storage to force the frame is not accepted. The draft is
not registered in matching units or counted as C coverage.

The endpoint candidate supplies four transformed positions using scratchpad
rotation/matrix storage, ordinary mode-zero terrain pitch and character height,
or stealth target/root origins with repeated live yaw/action reads. It preserves
unchecked character/action indexing and the kind-19/no-preference path. With
`--endpoint-draft`, the same complete camera replay also passes on a fourth
machine with both independent clipping C and this candidate: 2,508 endpoint calls
execute. This is bounded behavior evidence while the exact stack layout remains open.

Exact recovery is 395 C functions / 230,612 text bytes in 286 units, with 1,854
C rodata bytes and 401 reviewed game entries. All thirteen images remain exact;
24 tool tests and 149-file Python lint/format checks pass. Inventory stays at
519 provisional game entries, one conflicting extent, one gap, 37 unresolved calls
and 329 unresolved data pointers. The other twelve images still have zero C recovery.
Continue the complete camera placement caller `8005ff7c`/748 and first-person
camera `80060314`/1500, with the endpoint frame boundary retained for further review.
The full multi-image game/engine goal remains active.

The next placement caller interpolates look endpoints with the clipped fraction,
uses the >1023 wall-push gate, and applies three-sample history filtering only when
snap!=1 and mode!=15. Its mode-15 full GsRVIEW2 copy includes untouched stack roll
and parent words; do not silently zero them. The first-person helper gives down/
right inputs precedence when opposite directions are held, applies short clamps,
and uses a fifteen-query ceiling scan plus distinct signed /4 and /8 smoothing.


Camera clipping was committed as `d132b6c` (Codex). SelectStealthCamera
`800608f0`/480 now matches in `camera_stealth.c`. The normal compiler profile and
CameraActor GP access reproduce every instruction. Explicit placement calls on
successful probes and the shared variant index preserve the retail control flow
and address arithmetic without compiler-only storage or special flags.

Preferred selection caches the signed character index before its first RNG call,
uses zero for characters >=3, and retains unchecked negative indices. An odd coin
selects the current action's character pose for one transform/clip attempt. A
rejected or skipped preferred pose draws another random number and tries seven
variant-3 poses in cyclic order. Fractions >=4096 accept a pose. Exhaustion falls
back to the current action's variant 3 when preferred is nonzero, or fixed row 2,
variant 3 otherwise. Actor/rotation/action reads stay live at the original call
boundaries. StealthCameraPoses describes the verified 128-byte row / 32-byte
variant layout at `8008463c`; the original table bytes remain preserved data.

`check_camera_stealth.py` reuses the camera/GTE/owned-state machine and real SDK
RNG. All 832 focused cases pass retail, rebuilt and independently linked C. They
cover both coin outcomes, every random starting row, success at each search step,
exhaustion, signed character/action edges, non-boolean preference, clip thresholds
and actor/rotation/action/character changes across calls. Full owned state, ordered
helper calls, RNG state and returning ABI agree. Endpoint, clipping and placement
are supplied boundaries only in these focused selection cases.

All 5,520 existing JP camera records pass on the same three builds with actual
terrain, geometry and SDK math: 139 stealth selections, 1,740 placements, 2,782
first-person updates and 2,508 endpoint transforms execute. All builds receive the
same initial stack pattern, then retain stack writes across records. Saved state,
complete guarded memory, call order, ABI and immutable MCD terrain agree. Existing
world attachment, underwater and view boundaries remain; this does not establish
ordinary-input play or rendering, or count the preserved callers/SDK as C.

Two additional complete candidates are retained under `nonmatching/game.exe/`:

- `camera_first_person.c`, MakeFirstPersonCameraDifference `80060314`/1500,
  matches all non-stack instructions. Its 120-byte frame differs from retail 136
  in 71 stack instructions. The six local target-view stores are required; directly
  writing final deltas would omit 36 text bytes. The candidate preserves opposite
  input precedence, short wrap before angle clamps, hero/action height selection,
  action-0x401 wall bypass, fifteen ceiling probes, positive-pitch signed division
  by three, negative-pitch arithmetic shift and final /4 and /8 truncation.
  Strict replay with this candidate alone passes all 5,520 records, including
  2,782 first-person calls. The sixteen-byte extent between target and anchor
  remains unexplained and contributes no exact C coverage.
- `camera_placement.c`, SolveCameraPlacement `8005ff7c`/748, differs in eight
  stack instructions: frame 128 versus retail 144, plus saved-register slots.
  All local offsets and non-stack instructions match. It retains fixed-point
  interpolation, wall/floor gates, mode-15 full view copying and three-sample
  history filtering. The unused sixteen-byte extent before saved registers is
  unresolved. Strict replay with this candidate alone fails at zero-based record
  11: the later first-person ray carries a different untouched fourth vector word,
  also copied to collision scratch `800c3024` (-2141 retail, -1805 candidate).
  Recorded camera XYZ fields agree at that point; complete guarded state and call
  payloads do not. Do not mask the word, reset the stack per record or zero the
  original uninitialised view/anchor fields to claim equivalence.

The endpoint candidate also passes the stricter common-initial-stack replay on
all 5,520 records by itself. `--draft first_person`, `--draft endpoints` and
`--draft placement` select these independent diagnostics; placement is currently
expected to fail the unchanged full-state comparison. Combining all three also
fails at record 11. Their matching gaps stay open without artificial frame padding.

Exact recovery is 396 C functions / 231,092 text bytes in 287 units, with 1,854
C rodata bytes and 402 reviewed game entries. All thirteen image checks, 24 tool
tests and 150-file Python formatting/lint checks pass. The primary inventory
remains 519 provisional game entries / 449 SDK entries, one extent conflict, one
gap, 37 unresolved calls and 329 data pointers. A separate current-Ghidra report
still contains broader conflicting proposals; it does not replace that baseline.
The other twelve images have zero C recovery. Continue the complete camera
dispatcher `80060ad0..80061a1c` and initialization `80061a1c..80061ad0`, while
preserving the stack-layout and ordinary-play boundaries. The full goal is active.


Stealth camera selection was committed as `ce24320` (Codex). InitCamera
`80061a1c`/180 now matches in `camera_init.c` with the normal compiler profile.
It first disables the model color effect, using the previously recovered helper.
A null actor resets roll, mode and snap without replacing CameraActor or touching
the other view fields. A non-null actor replaces the owner, copies all four
position words into look/roll and then into eye/look-X, clears roll and immediately
updates the camera. The overlapping copies deliberately leave look-X equal to the
position's fourth word; neither a three-component copy nor an assumed zero pad is
equivalent. The view parent, aiming, history and unrelated state stay untouched.

`check_camera_update.py` passes 112 null/owner/alias/color/live-read cases on
retail, rebuilt and independently linked C. It executes the actual color-table
helper, including restoration of all 2,048 bytes when the raw previous mode is
nonzero. The update boundary records the complete intermediate view and permits
mutations. Full owned state, callback order, live position reads and ABI agree.
The same three builds pass all 5,520 existing JP camera records with real terrain
and SDK math. World attachment, underwater presentation and final view submission
retain the recorder's boundaries; this does not establish ordinary play/rendering.

`nonmatching/game.exe/camera_update.c` reconstructs the complete UpdateCamera
`80060ad0`/3916 dispatcher. Its local left/right probe initializers reproduce the
sixteen small-data bytes at `8008e9a8`. It retains look/item aim, reverse/held/death
views, stealth transitions, swim poses, action-table selection, four wall probes,
view submission and underwater color policy. Live actor reads, signed motion
count at +122, unchecked table indexing, short wrap, timer decrement, strict death
node bounds and early returns are preserved. The PC model supplies algorithm
context but its safe indexing, snapshot reads and optional view settings are not
substituted for retail behavior.

The dispatcher has exactly 21 instruction differences: fourteen stack-frame/save
instructions (144-byte frame versus retail 160) and seven register choices in the
held-camera no-hit reflection. All local offsets, other instructions and branch
destinations match. The unused sixteen-byte extent before saved registers remains
unexplained; no dummy local, padding, register pin or compiler exception is added.
The candidate and its small data remain outside matching coverage.

`--update-draft` adds a fourth machine and diagnoses all saved records without
masking differences or resetting the stack between updates. Recorded camera,
history, smoothing, RNG and terrain fields agree in all 5,520 records. Full-state
comparison fails in 148 records, all on the candidate machine: each changes the
fourth ray-vector word at collision scratch `800c3024` and corresponding callback
payloads. Callback counts and instrumented entry counts agree. At record zero,
retail has `b8a79685` and the candidate `c8b7a695`, from distinct locations in the
identical initial stack pattern. The diagnostic writes ignored mismatch details
and exits with failure. Strict replay remains the default; identical XYZ is not
treated as complete equivalence. Standalone fixture linking now permits declared
small data within its existing bounded reservation, as exercised by this candidate.

Exact recovery is 397 C functions / 231,272 text bytes in 288 units, plus 1,854
rodata bytes and twelve small-data bytes. There are 403 reviewed game entries,
including six separately counted handwritten functions. All thirteen images,
24 tool tests and 151-file Python formatting/lint checks pass. Inventory retains
519 provisional game / 449 SDK entries, one extent conflict, one gap, 37 unresolved
calls and 329 data pointers. Continue the adjacent HUD `80061ad0`/264 and
`80061bd8`/1284, while keeping the camera stack layout, older nonmatching drafts,
SDK/other-image recovery and ordinary-play evidence open. The full goal is active.


Camera initialization and dispatcher evidence were committed as `2912209` (Codex).
The adjacent complete HUD unit now matches in `hud.c`: InitHud `80061ad0`/264,
DrawHud `80061bd8`/1284, DrawHudNumber `800620dc`/392 and ShowActorHealth
`80062264`/172. All 2,112 bytes compile with the normal profile and one verified
HudPulse GP declaration. Cached breath width, separate RGB stores, an indexed
five-slot loop and integer digit base/priority reproduce the original arithmetic,
live reads, store order and register use without compiler exceptions or padding.

Initialization positions four awareness sprites and player/enemy fill/frame
sprites, clears five actor/timer slots and partially initializes two quads. It
does not reset pulse or overwrite unrelated sprite/quad metadata. Health requests
scan all five slots for duplicates before selecting the first null pointer. A
duplicate does not refresh the timer. Actor kinds with all 0xe0 bits set get -1;
other kinds get 300. A null request returns without dereferencing null whether
the slots contain a null entry or are full. Timer state alone does not free a slot.

HUD drawing calls the still-preserved item strip first. Player/enemy widths keep
signed division then unsigned-short truncation, different low-health blink limits
and poison colors. Breath width uses one cached read and signed division by 100.
Awareness preserves the full signed counter, low-byte color arithmetic, -32768
clear sentinel and distinct -2/-1/zero modes. The pulse reset follows player frame
submission and precedes enemy blinking. Each live enemy slot is read again after
number drawing; positive timers decrement after both fill/frame submissions and
only reaching zero releases the pointer. Nonpositive timers remain unchanged.
Zero maximum health retains the original BREAK 7 and partial submissions.

Number drawing emits the least-significant digit first, then a one-pixel black
shadow, retaining live sprite changes at each draw call. Four-byte color writes
also change the RGB padding byte. X/Y narrow on every update; U is restored to its
cached integer base at exit. Zero uses its distinct two-submission path without
the normal final five-pixel leftward movement. Negative values use wrapped signed
negation and signed remainder; INT_MIN therefore produces negative digit offsets,
not the PC HUD's unsigned-absolute-value glyphs. Depth is narrowed by DrawSprite.

`check_hud.py` reuses the existing instruction/ABI/guard fixtures and private
`hud-oracle.py` recording. Initialization, 480 numeric cases, 352 ownership cases,
67 drawing edges and two zero-maximum division traps pass retail, rebuilt and
independently linked C. Checks include all byte actor kinds, duplicate/full/null
slots, extreme health/maxima/pulse/radar values, coordinate/texture wrap, packed
color padding, timer boundaries and callback mutations of sprites, owner, health,
radar and tracked pointers. Exceptional paths compare the selected trap and partial
state rather than requiring an epilogue that does not execute.

All 4,260 existing JP HUD updates across 31 recorded sequences also pass all three
builds: 43,063 numeric draws and 322 health requests execute. The replay retains
state between ticks, executes the actual item selection/pickup helpers and the
recorder's reticle instruction slices, and compares every recorded field plus
complete guarded memory, full sprite/quad submissions, call order and ABI. GPU
submission remains bounded; this is neither pixel validation nor ordinary-input
mission play. The item strip and notification drawing bodies remain preserved
instructions and do not count as new C.

Exact recovery is 401 C functions / 233,384 text bytes in 289 units, with 1,854
rodata and twelve small-data bytes. Six handwritten functions remain separately
counted; there are 407 reviewed game entries. All thirteen image checks, 24 tool
tests and 152-file Python formatting/lint checks pass. The primary inventory is
still 519 provisional game / 449 SDK entries, one conflicting extent, one gap,
37 unresolved calls and 329 data pointers. Continue DrawItemHud `800515b0`/444
and pickup-notification drawing `80051c4c`/352, using these saved records, then
review the mission/campaign loop `80062310` and its existing campaign-route oracle.
Camera stack-layout differences, older nonmatching functions, SDK/other images
and ordinary-play validation remain open. The complete goal is active.


Health/awareness HUD recovery was committed as `dfcc830` (Codex). The remaining
item strip now matches in `item_hud.c`: DrawItemHud `800515b0`/444. Pickup drawing
DrawPickupNotifications `80051c4c`/352 extends the existing `item_notify.c` unit;
its previously recovered 156-byte registration routine remains unchanged. The
normal compiler profile and verified ItemSelectionRow GP declaration reproduce
all 796 new bytes. Short coordinates and initializing the cached start alongside
the loop counter retain the original integer promotion and register lifetimes.

The strip searches the 21-slot inventory and displays at most five occupied
slots, omitting the numeric count for item zero. It retains the selected index
after inventory search but reads the live player/inventory again after drawing.
Cursor rotation wraps by -0x4000 and the row changes only after cursor submission.
A high-bit selection or failed search skips the entire notification update; a
zero-row search accepts low-seven-bit indices beyond the inventory without adding
a clamp. A valid empty traversal still advances notifications.

Notification drawing tests timer bit two before decrementing each occupied
slot's signed short timer. Negative item slots neither consume space nor age.
Expired entries are removed only from the front, with at most four shifts; an
expired later entry behind a live or negative front remains. The final item field
is cleared to -1 but its timer is retained. A timer initially zero becomes -1
and therefore does not expire. Sprite indices and callback-time reads remain
unchecked as in the original.

`check_item_hud.py` extends the existing HUD/selection/guarded-memory fixtures.
168 notification and 365 strip cases pass retail, rebuilt and independently linked
C, including holes, zero/negative/wrapping timers, cursor-as-item indices, empty/full
inventories, all relevant selection gates and callback changes of actor ownership,
counts, cursor and queue. All 4,260 saved JP HUD updates also pass all three builds,
executing 4,040 notification updates and 730 pickup registrations. The complete
HUD, item strip and notification unit are independently linked together for that
replay; real numeric drawing and inventory search execute. Original HUD ownership,
arithmetic and division-trap checks also pass after generalizing fixture routes.
Full guarded state, complete sprite/quad payloads, call order and ABI are compared;
the existing GPU/reticle boundaries do not establish pixels or ordinary play.

Exact recovery is 403 C functions / 234,180 text bytes in 290 units, plus 1,854
rodata and twelve small-data bytes. Six handwritten functions remain separate,
for 409 reviewed game entries. All thirteen images, 24 tool tests and 153-file
Python formatting/lint checks pass. Inventory retains 519 provisional game /
449 SDK entries, one extent conflict, one gap, 37 unresolved calls and 329 data
pointers. Continue campaign dispatch `80062310` with the
existing route oracle, retaining the camera stack-layout differences, older drafts,
SDK/other-image recovery and ordinary-play validation as unresolved work. The
complete goal remains active.


Item-strip and pickup-notification recovery was committed as `ccb71c3` (Codex).
The complete campaign dispatcher now matches in `campaign.c`: RunCampaign
`80062310`/1180. It publishes each sequence and resource/map before releasing the
file pack, restores the gameplay pad map, updates the saved mission on an exact
start-row match, then dispatches introduction, movie, event, gameplay or results.
The adjacent map/character pair at `8008ebe0` is a four-byte MissionArea structure;
using that verified layout resolves retry-store scheduling. A local masked kind
and signed-short handler contracts reproduce the remaining branch/register shape.
No padding, compiler exception, raw instruction or special register is needed.

The loop retains signed-short sequence indices and return status. Event skip
follows only movie/event links and does not test zero inside that chain. Gameplay
failure reads the live current sequence's failure link; event or gameplay with a
missing successor invokes the failure screen. A terminal movie forces status -2
if the live sequence is still a movie, even when its handler returned -3. Retry
uses the saved byte mission index without bounds checks, resets resident/previous
area state and scans consecutive signed-short rows until gameplay. Neither scan
adds the PC implementation's cycle/bounds protection.

Save-enabled status zero hands off only when the cached successor matches a
mission start, storing that mission before the call. Other non-retry, non-abort
negative statuses take the original flag update and SAVE.EXE path. The original
redundant status -1 flag branch remains. The next link stays cached across all
handler, loading and handoff boundaries; current sequence/character and selected
mission reads remain live where the instructions reload them. The saved byte at
+0x7bd is now named selected_mission.

`event_sequence.c` also matches RunEventSequence `8006340c`/48. It loads the event
module, calls its fixed entry at `800d12cc` and narrows its return to signed short.
The module load result is not checked. The overlay's own code remains preserved
and is not counted as recovered by this wrapper.

`check_campaign.py` reuses the existing instruction/ABI/guard fixtures and private
campaign-route recorder. All 399 owned transitions and 37 event-wrapper cases
pass retail, rebuilt and independently linked C. They check all five phase kinds,
unknown kind fallthrough, status narrowing, terminal movie override, retries,
signed link wrap, out-of-range character/mission inputs backed by owned memory,
callback mutations, save handoff and a multi-sequence run. Full guarded state and
state observed at every boundary agree; returning paths restore the ABI. The
wrapper checks module-load/entry order, ignored load results and live mutations.
All 483 saved JP route records also pass, preserving their stops at the second
pack entry or failure-screen entry. Phase handlers, file transport and executable
handoff remain supplied boundaries; no ordinary-play or overlay execution claim
follows from these records.

Exact recovery is 405 C functions / 235,408 text bytes in 292 units, plus 1,854
rodata and twelve small-data bytes. Six handwritten functions remain separate,
for 411 reviewed game entries. All thirteen images, 24 tool tests and 154-file
Python formatting/lint checks pass. Inventory remains 519 provisional game /
449 SDK entries, one extent conflict, one gap, 37 unresolved calls and 329 data
pointers. Next recover mission preparation `800646bc`, then complete RunMission
`80064a34`, using `campaign-oracle.py`, `mission-oracle.py` and their existing
entry/exit, objective/countdown and population records. The camera stack-layout
and older nonmatching boundaries, SDK/other images and ordinary-play validation
remain open. The complete goal is active.


Campaign routing and event handoff were committed as `d2f4c78` (Codex).
`nonmatching/game.exe/mission_prepare.c` reconstructs complete PrepareMissionArea
`800646bc`/888. Its instructions and stack layout match except for five epilogue
instructions: retail stores previous map/character before restoring RA/S1/S0,
whereas the candidate restores those registers before the stores. The two loads,
return and stack adjustment match. Explicit returns, straightforward equivalent
control forms and signed/unsigned return hypotheses did not resolve this. No
volatile annotation, instruction patch, padding or compiler exception is used.
The complete draft remains outside matching coverage.

Preparation mutes master volume, skips results/reset/title/buffer work for low
objective kinds three and four, and always publishes the final live map/character.
Other kinds call results with -1 before comparing the previous area. The backward
mission-start scan decrements even on the successful comparison; the subsequent
forward scan therefore begins one row before the matched start. This differs from
a safely bounded search beginning at the start. It clears sixteen statistics bytes
and only carry flags, health, inventory slot zero and breath when that scan finds
the current sequence or the map is one. Other carried items and neighboring bytes
remain unchanged. The saved health, 21 inventory bytes and breath are now named;
MissionStatistics includes its observed trailing time_tenths word.

Title lookup is a first-match scan of twelve byte map/image pairs for the live
character. A positive signed-short read result polls until nonnull, parses TIM,
sets palette entry fifteen's high bit, creates a tiled background with scrolly 16
and attribute bits 0x50000000, draws and frees it and its file. Missing or failed
reads still reach buffer switching. DrawingPage uses short wrap for 1-page;
packet selection is cached across GsSetWorkBase, then the live page is read again
for the ordering table. Final area publication follows GsClearOt callbacks.
The standard 36-byte GsBG layout is verified against its T2 construction/callers;
its constructor/draw/free bodies remain unrecovered.

`check_mission_prepare.py` reuses the campaign boundary snapshots and existing
instruction/ABI/owned-memory/TIM fixtures. SDK sprintf, GsGetTimInfo and memset
execute. All 310 owned cases pass retail, rebuilt and independently linked draft,
covering all sixteen low objective kinds, same/changed areas, both reset outcomes,
the preceding-row scan quirk, signed page/read extremes, successful title polling,
palette/background edits and callback changes of stats pointer, area, ordering
table and page. Full guarded memory and boundary-time state/call order agree.
All 336 existing JP campaign-entry records pass as well. File transport, master
volume, results, background allocation/drawing/free and GPU operations remain
bounded. This does not prove pixels, disc behavior, ordinary play or byte matching.

Continue complete RunMission `80064a34`, with the existing campaign exit and
mission objective/countdown/population records. The preparation epilogue difference
joins the explicitly tracked matching boundaries; recovery totals remain 405 C
functions / 235,408 text bytes. The complete goal stays active.
All thirteen image checks, 24 tool tests and 155-file Python formatting/lint
checks pass after the shared type additions. The standalone comparison still
reports exactly the five documented epilogue differences and fails as intended.

Mission preparation was committed as `39a816c` (Codex). `src/game.exe/mission.c`
now recovers complete RunMission `80064a34`/5,588 and its 24-byte objective jump
table at `80013350`. Both match under the unchanged compiler profile. A local
pointer shared by the seven map-twelve stealth assignments preserves the original
address-load scheduling; normal RECT field order and a conditional failure-count
expression resolve the other final differences. The signed-short function contract
also preserves the already-matching campaign caller. No padding, instruction
patches, volatile barriers or exceptional flags are used.

The function preserves the complete ordered loading pipeline, equipment cancel,
character-specific weapon/model overrides, map-twelve stealth table replacement,
health/poison/weapon/inventory restoration, distant actor collision suppression,
three target slots and population counters. It retains all six objective types,
signed coordinate/time arithmetic, attack-state deferral, outcome countdowns,
results fade cutoff, music/radar scheduling, pending file completion and cleanup.
Objective two can overwrite its detection failure with a successful exit in the
same tick. Population counts wrap as bytes and count zero-health actors, while
target completion tests nonzero rather than positive health. Cached objective
parameters remain distinct from live sequence reads for failure and successor links.

Pause rendering parses the original four-bit TIM and submits individual nonzero
palette pixels to the other drawing page. Input history, healing and power commands,
vibration reset, mute/resume and the sixty-tick reset hold remain in source order.
Retail leaves its initial previous-buttons register, pause history and the reset
path's finish-tick slot uninitialized. The matching source retains these behaviors;
owned cases seed the same caller stack and preserve the returned-call ABI. Those
fixtures do not establish the stack contents produced by all real callees.

The previous preparation note's "breath" name is corrected: saved `+0x7de` copies
actor `+0x1a`, the selected item, while actor breath is at `+7`. The ten-byte
statistics prefix now names objective, outcome, bosses, guards and civilians.
Its `+8` counter is detections, also charged by pause healing and power attacks;
the initialized MissionStats pointer is `800107e0`, so this aliases the already
named SaveState detections byte at `+0x7e8`. The saved controller byte `+0xd` selects
one of four pad mappings. Existing users are renamed without changing their bytes.
Effect initialization/reset accept the map argument supplied by the mission caller;
their bodies ignore it and retain their exact instructions.

`check_mission.py` reuses the existing instruction machine, ABI checks, owned guards,
TIM fixtures and private mission/campaign recorders. All 346 owned startup,
complete-exit, pause/cheat, reset, carry-alias and callback-mutation cases pass retail,
rebuilt and independently linked C. Another 1,200 music/radar cases check track
selection, short narrowing and vibration cadence. All 240 saved population cases,
1,800 objective cases / 19,944 condition-countdown steps and 600 carry/time exits
pass with full owned-state and boundary-order agreement. The exit adapter retains
the recorder's bounded slice; objective records start through complete loading and
supply their recorded state at the collision boundary. File/overlay transport,
actor/resource bodies, presentation and audio hardware remain supplied boundaries.
This is not ordinary-play validation or recovery of those callee bodies.

Current exact coverage is 406 C functions / 240,996 text bytes in 293 units,
plus 1,878 rodata and twelve small-data bytes; the six assembly functions remain
separate. Continue UpdateAmbientSound `80066008` and the remaining actor lifecycle
callees, then the other mission/campaign phase bodies and images. Preparation's
five epilogue differences, camera/older drafts and ordinary-play evidence remain
open. The complete goal remains active.
All thirteen image checks, 24 tool tests and 156-file Python formatting/lint checks
pass. The campaign's 399 owned transitions, 37 wrapper cases and 483 saved routes
still pass, as do preparation's 310 owned cases and 336 saved entries. Inventory
is 412 reviewed of 519 provisional game entries, with 449 provisional SDK entries,
one extent conflict, one gap, 37 unresolved calls and 329 data pointers.

`src/game.exe/audio_ambient.c` now recovers complete UpdateAmbientSound
`80066008`/572 under the default compiler profile. It preserves positive interval
expiry and signed wrapping elapsed time, negative interval thirty-tick/random
gates, alternating base/variant voices, the map 21/23 sound choice, pitch changes,
exact RNG call order and restoration of the caller's voice slot. Zero intervals
do nothing; negative intervals do not update the base timer. Variant playback
resets the note to 36, while base playback retains the incoming note.

The existing audio fixture now also executes independently linked ambient C.
880 owned timing, rollover, seeded variant, unchecked map-index and short voice/
pitch cases agree on retail, rebuilt and independent C, including full observed
sound arguments, RNG state, guarded memory and returned-call ABI. All 8,000 saved
JP audio records pass with persistent state: 2,672 direct, 2,653 positional and
2,675 ambient operations. Actual playback, RNG and SDK math execute; key-on/off
remain supplied hardware boundaries. This is instruction evidence, not audible
output or ordinary play.

Coverage is 407 matching C functions / 241,568 text bytes in 294 units, plus the
unchanged 1,878 rodata and twelve small-data bytes. Inventory is 413 reviewed game
entries of 519 provisional, alongside 449 provisional SDK entries; its outstanding
extent/gap/call/data counts are unchanged. All thirteen image checks, 24 tool tests
and 156-file Python formatting/lint checks pass. Continue UpdateAndDrawActors
`8001c8f0`, then remaining mission/campaign bodies and images. The complete goal
remains active; the preparation/camera matching boundaries and ordinary-play
evidence remain open.

Ambient sound was committed as `f5df2bb` (Codex). Complete UpdateAndDrawActors
`8001c8f0`/712 now matches in `src/game.exe/actor_frame.c`. Post-incrementing the
actor index in the update call reproduces the original induction-pointer move
without padding or exceptional compiler options. The existing reviewed scratchpad
macros contribute 24 inline instruction bytes, reported separately within C
coverage just like the effect dispatcher.

The caller clears visibility before updates, reloads both loop counts and each
subsequent list entry, and retains the current actor across rendering callbacks.
Player state four/action 0x520 sets ordering bias -10; other bodies retain the
incoming bias until the unconditional post-weapon reset. Shadows require positive
health and exclude kind group 0x70. Only the first three weapon-model slots draw.
Attack-state trails check weapon radius, the current trail pointer and the cached
attack part mask. Skipped definitions do not advance the trail slot. Coordinates
are cached across a projected endpoint pair, but the model and trail pointer are
live at the next observed read. Only the second endpoint supplies signed depth.
Group termination reloads the actor's current weapon-base kind after every record.

`check_actor_frame.py` reuses the actor-update, ABI, owned-memory and trail fixtures.
251 draw/shadow/weapon gate cases, 442 sampling/ring steps and sixteen live-state
mutation cases agree on retail, rebuilt and independently linked caller C. The
trail-buffer body executes directly, including shared slots and forty samples
over twenty complete frames. Shadow boundaries check the saved caller stack,
scratchpad reservation and restored ABI. Another 24 cases execute the recovered
UpdateActor body through this caller, including visibility and offscreen attacks.
All 10,000 existing JP actor-tail records pass through the complete caller too.
Physics/input/pose/terrain retain the previous update fixture's boundaries;
model drawing, projected points and shadow bodies are supplied here. These checks
do not establish pixels, all callee behavior or ordinary play.

Coverage is 408 matching C functions / 242,280 text bytes in 295 units; rodata,
small-data and the six handwritten functions are unchanged. All thirteen images
match, and all 24 tool tests / 157-file Python formatting/lint checks pass.
Inventory is 414 reviewed of 519 provisional game entries, plus 449 provisional
SDK entries; the one extent conflict, one gap, 37 calls and 329 data-pointer
boundaries remain. Continue UpdateActorActivation `8001e318`/2,092 with the existing
1,000 twelve-actor activation records, then other mission/campaign phase bodies
and images. Preparation/camera and older matching drafts remain unresolved.
The complete goal stays active.

Actor traversal was committed as `ca2fabd` (Codex). Complete UpdateActorActivation
`8001e318`/2,092 now matches in `src/game.exe/actor_activation.c` under the default
compiler profile. Separate shift/mask statements, the original short counters
and reused full-width value preserve register allocation without exceptional
flags, padding or instruction patches. The constant-zero policy still produces
both alternate branches with the original compiler.

The thirty-tick budget uses consumed drawing-packet bytes, not elapsed frame time.
It moves the limit one step toward the signed-short budget and does not clamp
incoming invalid limits. Two fixed 36-entry partitions put active corpses and
suspended living actors first using the original unstable swap order. Retirement
honors live camera ownership and kind-mask exemptions, vertical limits, visibility
and finished-corpse state. Resetting a living actor copies home XYZ but retains
the position's fourth word; a corpse instead copies all four position words home.
Patrol state resets after the action call, followed by weapon/collision removal.

Resume quota uses the active count captured before retirement. The outer visible
band resumes actors without consuming quota, including corpses and exempt kinds;
heading-based resumption consumes quota and accepts negative nonzero health.
Only positive health refreshes the weapon. Eye position is a cached four-word
copy, while the heading uses live view globals. Flags, collision and pose calls
retain their original order and observed callback mutations.

`check_actor_activation.py` reuses the existing instruction/math, ABI and guarded
memory fixtures. 108 budget/cadence, four partition/capacity, 322 range/health/
heading and 23 home/live-state cases agree on retail, rebuilt and independently
linked C. Nine more steps execute actual body-collision allocation, retirement
and reactivation, including retained disabled records and corpse quarter-height.
All 1,000 existing JP twelve-actor activation records pass as well. Action,
weapon and pose bodies retain their recorder boundaries; arithmetic and SDK math
execute. These are instruction records, not ordinary-play evidence.

Coverage is 409 matching C functions / 244,372 text bytes in 296 units; rodata,
small-data and six handwritten functions are unchanged. All thirteen images
match, and 24 tool tests / 158-file Python formatting/lint checks pass. Inventory
is 415 reviewed of 519 provisional game entries, with 449 provisional SDK entries;
the extent conflict, gap, 37 calls and 329 data-pointer boundaries remain.
Continue the remaining frame/presentation and mission lifecycle bodies, beginning
with PresentFrame `80017280` and SwitchDrawingBuffer `800174c4`, whose packet-byte
accounting was verified while recovering activation. Preparation/camera and older
matching drafts remain open, as does complete ordinary-play validation.
The complete goal remains active.

Actor activation was committed as `e420e9e` (Codex). Complete PresentFrame
`80017280`/580 and SwitchDrawingBuffer `800174c4`/316 now match in
`src/game.exe/{present_frame,drawing_buffer}.c`. The presentation caller retains
both source branches' page/work-base handoff; the compiler shares their trailing
instructions exactly. Buffer switching caches its base as an integer address,
preserving the original addition operand order. Both use the default compiler
profile without padding, instruction patches or exceptional flags.

Packet consumption is a signed difference. Reaching 0x14000 bytes resets graphics
and skips synchronization, submission and clock advancement, but still selects
and clears the next page. Negative intervals submit without waiting or advancing
the clock. Normal presentation subtracts 240 scanlines per requested interval
(or 240 for interval zero). An on-time call compacts the ordering table, waits the
requested interval and advances one tick. A late call during a pending file read
also compacts/waits but advances three ticks. Otherwise the persistent signed
phase advances modulo seven; six calls advance one tick without an additional
wait/compaction, and the seventh waits VSync(0) and advances three. Submission
still occurs for all of these non-overflow decisions. The simpler buffer wrapper
always advances one tick for a nonnegative interval. Neither routine clamps
invalid incoming pages, phases or wrapping clock values.

The short at `8008e4de` remains explicitly named PresentationUnknownFlag: this
GAME.EXE function resets it, but the evidence does not establish a broader role.
The capture's display decision is the local mode register, not this word.
Live page, ordering-table, color, file-read and tick reads retain their positions
across callbacks; the return value reloads the page after GsClearOt.

`check_presentation.py` reuses the existing instruction/ABI, owned-memory and
DMA-chain fixtures. 1,365 overflow/timing/arithmetic cases and twenty callback
mutations agree on original, rebuilt and independent C. Eighteen more cases run
actual CompactOrderingTable, SDK work-pointer access and GsClearOt descriptor
setup, with supplied low-level table fill and GPU boundaries. Twenty-one
persistent late-frame steps verify three full phase cycles.

All 2,320 display calls in the existing BizHawk training-final capture also pass:
1,511 decisions use mode one, 694 use mode zero, and 115 use mode six. The checker
imports the existing capture reader and compares recorded state, clock/page/work
ownership and the observed decision register. Its VSync input is reconstructed
from the captured lateness word by undoing the known interval subtraction; it
does not supply the decision itself. Each call begins at its recorded boundary.
This verifies the presentation policy under those supplied hardware responses,
not raw VSync measurement, GPU pixels, complete SDK behavior or whole-game play.
The movie, RAM and trace remain external to Git.

Coverage is 411 matching C functions / 245,268 text bytes in 298 units, plus the
unchanged read-only/small data and six assembly functions. All thirteen image
checks, 24 tool tests and 159-file Python formatting/lint checks pass. Inventory
is 417 reviewed of 519 provisional game entries, alongside 449 provisional SDK
entries; the extent conflict, gap, 37 calls and 329 data-pointer boundaries remain.
Continue graphics initialization `8001715c`/292, then LoadMissionActors `8002f6f4`
and remaining mission/engine bodies. Preparation/camera and older nonmatching
drafts, the other twelve images and full ordinary-play evidence remain open.
The complete goal remains active.

Presentation was committed as `7ddc56d` (Codex). Complete InitGraphicsSystem
`8001715c`/292 now matches in `src/game.exe/graphics_init.c`. It preserves the
NTSC selection, disabled display, 320x240 SDK graph/buffers, projection 300,
full zeroed reference view, depth limit 1,750, and initial clock/page/work/table
ownership. The two 2,048-tag table origins are 0x2040 bytes apart, with a 64-byte
gap between their active ranges. Only the selected initial table is cleared.
The late-frame phase, lateness, consumed-packet count, presentation unknown flag
and background colors retain their incoming values. Font setup requests the
original location, window and 2,048-character limit; its SDK body remains separate.

`check_graphics_init.py` reuses presentation/ABI/owned-memory checks. Twenty
retained-state and six callback cases agree on retail, rebuilt and independent
C. Ten initialization-to-presentation, overflow, negative-interval and repeated
initialization steps also agree, including the actual ordering descriptor/table
spacing. SDK video-mode storage, memset, work-pointer access and GsClearOt
descriptor setup execute. Hardware graph/buffer/projection/view/font calls and
the low-level table fill are supplied boundaries. This does not prove hardware
setup, font capacity, rendered pixels or full ordinary play.

Coverage is 412 matching C functions / 245,560 text bytes in 299 units, with
unchanged rodata/small data and the six assembly functions. Continue complete
LoadMissionActors `8002f6f4`/1,068, using the existing placement, route, cast and
actor construction knowledge. Other image recovery, older nonmatching drafts,
inventory boundaries and ordinary-play evidence remain open. The goal stays active.
All thirteen image checks, 24 tool tests and 160-file Python formatting/lint
checks pass. Inventory is 418 reviewed of 519 provisional game entries and
449 provisional SDK entries; the existing extent/gap/call/data boundaries remain.

Graphics initialization was committed as `797f1c7` (Codex). Placement clearing
`80038ef0`/88, complete CreatePlacedActor `80039358`/504 and CreateActorPatrol
`80039708`/272 now match under the default compiler profile. Clearing changes only
placement kind/route and route owner/count. The other fields survive. Placement
construction preserves motion-700 availability/fallback, initial state and weapon
order, live XYZ copies, the kind-based target exemptions, four-word home copy,
thinking flag merge, yaw, patrol and inventory order. Its final registry index
uses ActorCount after inventory setup, without narrowing the subtraction.

Patrol creation uses the signed route index/count without validation. Zero count
clears only the pointer, retaining the incoming wait/index. Other counts allocate
(count + 1) * 12 bytes; negative counts still request allocation and write a home
terminator. Each 16-byte file point supplies X/Z and the low halfwords of action
and wait. The final point has home X/Z, zero action and wait -1. Count is reread
after allocation and during traversal. Successful construction resets wait/index.

The thinking API now exposes its signed-short caller input and explicitly treats
its bits as an unsigned mode inside the callee. This preserves the entire
existing 452-byte body and 72-byte switch table while reproducing the placement
caller's signed load. No padding, instruction patches or exceptional flags are
used. The recovered format is a 16-byte player start, forty 24-byte placements
and twenty 132-byte routes, with eight 16-byte points per route.

`check_actor_placement.py` reuses existing instruction/ABI, guarded memory,
allocator, model and actor-resource fixtures. Two retained-state clearing passes,
45 route count/index/truncation/callback cases, 329 actor-kind/motion/thinking
cases and four live-callback cases agree on retail, rebuilt and independent C.
Ten persistent construction steps additionally execute actual actor allocation,
model/coordinate setup, motion selection, thinking assignment/RNG, inventory,
collision registration and patrol allocation. Terminal weapon equip is supplied.
Resources are synthetic; this is bounded instruction evidence, not ordinary play.

Coverage is 415 matching C functions / 246,424 text bytes in 302 units, plus the
unchanged data and six assembly functions. LoadMissionActors remains a separate
nonmatching draft: the full algorithm is recovered, but its 192-byte frame differs
from retail's 256-byte frame and instruction/register scheduling remains open.
Do not add padding to force that match. Its copied start precedes placement clear,
route ownership precedes cast filtering, the file is freed before player creation,
and the final sight ranges use the live model depth. Next verify that caller
against owned and disc-backed layouts, then continue mission/engine recovery.
Other images, older drafts, inventory boundaries and ordinary play remain open.
The complete goal stays active.
All thirteen image checks and 24 tool tests pass; Python formatting/lint passes
for 161 files. Inventory is 421 reviewed of 519 provisional game entries, with
449 provisional SDK entries; the extent/gap/call/data boundaries are unchanged.

Placed actor/patrol construction was committed as `7a3fb16` (Codex). Complete
LoadMissionActors `8002f6f4`/1,068 is now retained as readable nonmatching C in
`nonmatching/game.exe/mission_actors.c`, with a dedicated bounded checker. The
candidate emits 1,068 bytes but 99 instruction words differ, including its
192-byte frame versus retail's 256-byte frame and register/scheduling choices.
The extra 64 retail frame bytes have no established source-level purpose. This
function remains excluded from matching coverage; no artificial padding is added.

The loader sets difficulty from the unsigned save byte, formats the live sequence
path, caches all four player-start words, clears old placement headers, and copies
the 3,616-byte layout prefix. All forty slots participate in route ownership,
including empty/rejected actors. Nonzero route indices are signed and unchecked,
and the last shared owner wins. Ownership precedes filtering; negative indices
can overwrite placement fields and those writes affect the subsequent filter.
The file is freed before player creation. Player thinking ID uses a reloaded
PlayerActor after the assignment call. Cast search uses the function's character
and map arguments, reads until -1 without a sixteen-entry limit, and observes
callee changes to later slots/table entries. Sight ranges read depth after the
last spawn, retain wrapping products and truncate signed division toward zero.
The remaining specified perception globals reset; neighboring words survive.

`check_mission_actors.py` reuses the placement/ABI/owned-state and volume reader.
149 sequence/difficulty/cast/arithmetic/route-alias cases and five callback cases
agree on original, rebuilt and independent draft. Two complete loader cases run
actual layout allocation/free, player and placed-actor constructors, models,
motion, thinking/RNG, inventory, collision and patrol allocation. Synthetic
resources, file transport and terminal weapon equip bound this evidence.

The JP volume contains 56 seq*.lay files among sequences 0..299. All 168
layout/character combinations pass with 765 accepted placement calls, using the
verified game/datamng.bin cast tables. This module, loaded at 800d0610, supplies
the dynamic data at 800d82ac; reading that area from GAME.EXE alone is insufficient.
The placement fixture now loads the same hash-checked module, also exercising
actual loot tables during its ten integration steps. Full 3,616/7,000-byte layout
inputs are retained in owned memory; the loader copies only its known prefix.
Disc cases bound actor construction and do not establish ordinary gameplay.

Coverage remains 415 matching C functions / 246,424 text bytes in 302 units,
plus the unchanged data and six assembly functions. Continue adjacent placement
retirement/mission actor cleanup and remaining game/engine bodies. The loader's
matching boundary, preparation/camera and older drafts, all other image recovery,
inventory boundaries and ordinary-play validation remain open. The goal is active.
All thirteen image checks, the updated placement/loader fixtures and 24 tool
tests pass; Python formatting/lint passes for 162 files. Inventory remains
421 reviewed game entries, with the existing SDK and boundary counts unchanged.

The loader evidence was committed as `3c93a01` (Codex). Seven complete placement
lifecycle routines now match: FindFreeActorPlacement `80038f48`/64,
RemoveAllPlacedActors `80038f88`/104, ResetPlacedActor `80038ff0`/532,
ResetAllPlacedActors `80039204`/100, RemovePlacedActor `80039550`/440,
FreeActorPatrol `80039818`/60 and ClearActorPlacementRoute `80039e90`/92.
They use the default compiler profile without padding, exceptional flags or
instruction patches. Explicit placement/route pointers and checking the empty
slot before caching the reset placement preserve the retail register allocation.
ActorUnknownE848 now has the observed Actor-pointer type; its broader purpose
remains unknown and its name is unchanged. Existing input code still matches.

Removal conditionally clears that pointer, frees patrol storage, clears the
positive placement route, retires body collision, releases motion state, frees
all five non-null weapon models in order, then the body model and actor. Duplicate
model pointers are not deduplicated. Only after those calls does it search the
live registry. A found actor is replaced by the last entry, its placement kind
becomes -1, and the moved actor's thinking ID selects the placement index update.
The old last registry entry remains. Removing the final actor reads its thinking
ID after vfree; the allocator retains that payload. An actor absent from the
current live registry still has resources released but retains its placement kind
and count. Nonpositive actor counts do not suppress the earlier release work.

Reset optionally frees the old patrol, copies placement XYZ/yaw, clears only
velocity XYZ, restores health from max health, resets pad/thinking storage and
reconfigures weapon, flags, motion, collision and inventory in order. Position
pad, home, destination and previous position remain. Its new patrol terminator
therefore uses the retained home. The all-placement wrapper passes free_patrol=0
and clears the returned actor's 0x10 flag. That path leaves previous
patrol allocations in place. Positive route clearing resets only the chosen
route header and placement route, regardless of another placement sharing it;
route payloads survive. Zero/negative routes and index -1 are retained/skipped.

`check_actor_placement_lifecycle.py` extends existing placement, instruction/ABI,
guarded-state, resource and allocator fixtures. Six patrol-free, 65 route/free-slot,
29 removal, 145 reset, six callback and two wrapper cases agree on original,
rebuilt and independent C. Fourteen persistent lifecycle steps execute actual
creation, model and motion setup, thinking/inventory, reset, body-collision
retirement, duplicate model frees, registry swaps and complete removal. Remaining
allocated blocks equal exactly the prior patrols retained by resets without free.
Terminal weapon equip remains supplied; assets are synthetic apart from the
verified game data module. This is bounded ownership evidence, not ordinary play.

Coverage is 422 matching C functions / 247,816 text bytes in 309 units, plus the
unchanged data and six assembly functions. All thirteen image checks and 24 tool
tests pass; Python formatting/lint passes for 163 files. The lifecycle fixture and
1,848 thinking-assignment / 66 actor-input cases pass. Inventory is 428 reviewed
of 519 provisional game entries, with 449 provisional SDK entries; the extent,
gap, 37 call targets and 329 data-pointer boundaries are unchanged.
Return to the remaining high-use game/engine matching boundaries, starting with
GetTerrainHeight `8002d960` and its probe/traversal callers. Remaining placement
editing utilities, loader/preparation/camera and other nonmatching bodies, other
images and complete ordinary-play validation remain open. The full goal is active.

Placement retirement was committed as `02ab404` (Codex). GetTerrainHeight
`8002d960`/1,392 now matches exactly in `src/game.exe/terrain_height.c` under the
default compiler profile. Rejecting out-of-range nodes with an early continue
recovers the original branch structure; sharing the flags local between cache
eligibility and later slope classification recovers register allocation. The
original 16-byte frame, arithmetic, instruction order and every text byte agree.
No padding, forced loads, instruction patches or compiler exceptions are used.

The existing height checker now compares retail, rebuilt and independently
linked matching C. Its floor, ray and shared probe comparisons include every
machine, with full context and cursor state carried between records. All 921
owned arithmetic/mask/slope/bucket/cache cases pass. Both existing JP terrain
datasets pass completely: each contains 46,000 floor queries, 11,500 rays and
17,250 probes, and the search dataset adds 11,500 traversals. This is 161,000
saved terrain-query records, with bounded SDK GTE operations supplied; it is
not ordinary-play evidence. The existing 371 supplied probe boundaries,
144 synthetic-map probes and 809 ray/traversal cases also pass.

Coverage is 423 matching C functions / 249,208 text bytes in 310 units, with
unchanged read-only/small data and six separately counted assembly functions.
All thirteen images are exact; 24 tool tests and 163-file Python formatting/lint
checks pass. Inventory is 429 reviewed of 519 provisional game entries, plus
449 provisional SDK entries. The one conflicting extent, one gap, 37 call targets
and 329 data-pointer targets without entries remain explicit review boundaries.
Continue ProbeTerrain and TraverseTerrainRay matching, then the remaining
game/engine bodies. Loader/preparation/camera and other nonmatching drafts,
the other twelve image recoveries and complete ordinary-play validation remain
open. The full goal stays active.

Terrain height was committed as `eebdf69` (Codex). ProbeTerrain `8002ded0`/772
and TraverseTerrainRay `8002e1d4`/1,152 now also match exactly with the normal
compiler profile. The probe captures the centre category while indexing its
initial transition table, then rejects missing/water/material-blocked corners
before the separate ledge check. That early continue preserves the retail option
reload. Traversal keeps the initial-miss return separate from its blocked-path
returns, reproducing the original duplicated address load and branch delay slot.
No artificial barriers, padding, patches or special compiler flags are used.

The four terrain query bodies now all have matching C. ProbeTerrain retains
its six previously reviewed stack-switch instructions (24 inline assembly bytes)
and original 56-byte frame; traversal retains its 48-byte frame. Signed counts,
widths and masks, strict thresholds, category direction, partial/default results,
water transitions, node-boundary skipping and cache/backtracking behavior remain.

The probe fixture now compares retail, rebuilt and independent C: 371 supplied
boundaries, 144 synthetic-map cases and all 17,250 existing sequential JP probes
pass. The existing ray fixture now links all four C bodies independently and
executes them together, with every machine included in state comparisons.
All 809 normalization/count/material/boundary/skip cases pass. Both existing JP
terrain datasets pass completely: 92,000 floors, 23,000 rays, 34,500 probes and
11,500 traversals, carrying actual cursor state between records. Supplied heights
isolate otherwise hidden zero-mask branches; bounded SDK GTE operations remain
supplied. These are instruction records, not proof of ordinary play.

Coverage is 425 matching C functions / 251,132 text bytes in 312 units, plus
unchanged read-only/small data and the separately counted six assembly functions.
All thirteen images, 24 tool tests and Python formatting/lint for 163 files pass.
Inventory is 431 reviewed of 519 provisional game entries, with 449 provisional
SDK entries and unchanged extent/gap/call/data-pointer boundaries. Continue the
adjacent SetModelPartCollision and NextModelCollision matching boundaries, then
remaining game/engine controllers. Other drafts, the other twelve images and
complete ordinary-play validation remain open; the full goal remains active.

Terrain probe/traversal was committed as `0ea42ae` (Codex). SetModelPartCollision
`8002e8f8`/240 and NextModelCollision `8002edc4`/320 now match exactly. Capturing
the part's existing slot in the same local used for a new allocation reproduces
the registration copy. Expressing the iterator as a for loop, with the first
candidate initialized before its combined bound/mask condition, reproduces the
retail cursor registers and second-candidate arithmetic. Both use the default
profile; no extra assembly, padding, forced loads or compiler exceptions are used.

Registration still checks capacity before looking at an existing registration,
clears all 48 bytes of a new slot, and marks removal without compacting or clearing
the old slot. Iterator failure gates retain cursor/distance as appropriate;
explicit nonnegative requests bypass contact bits and the active count. Failed
out-of-range requests still publish their cursor, and successful queries retain
the original low-halfword distances and untouched pad. T1 is related context,
not a substitute for these T2-specific behaviors.

The existing collision fixture now executes independently compiled registration,
generation/compaction, iteration and nearby-query C together on a third machine.
All complete-state comparisons include every machine. Its 317 iterator edges,
69 generation/compaction cases and 163 nearby-query cases pass. All 1,500 saved
JP contact sequences also pass: 6,000 updates, 89,806 iterator/direct-query pairs,
52,748 registration/removal calls and 19,500 nearby queries. SDK matrix/transform
boundaries are unchanged. The actor-helper fixture passes its nine registration
lifecycle and 45 body cases with independent matching registration C, plus the
existing 80 loot/RNG, 265 texture and seven equip cases. These remain bounded
instruction checks, not ordinary-play evidence.

Coverage is 427 matching C functions / 251,692 text bytes in 314 units, plus
unchanged read-only/small data and six separately counted assembly functions.
All thirteen images, 24 tool tests and 163-file Python formatting/lint pass.
Inventory is 433 reviewed of 519 provisional game entries, plus 449 provisional
SDK entries; the extent/gap/call/data-pointer boundaries remain unchanged.
Return to the complete actor-physics draft `8001d1d8`/4,416 and remaining
controllers, now backed by matching terrain and collision helpers. Older
loader/preparation/camera and other drafts, the other twelve images and complete
ordinary-play validation remain open. The full goal stays active.

Collision registration/iteration was committed as `20ccb31` (Codex). The complete
actor-physics draft `8001d1d8` now emits the correct 4,416 bytes under the normal
compiler profile, improving on 4,476. Its obsolete DeathVoiceMode reference is
corrected to MapStreamingBusy. Material typing, water-depth store selection,
captured blocked direction/wall angle and signed wall yaw follow the original
loads and branches. Shared contact-turn and collision-top helpers retain the
retail arithmetic and remove repeated turning code. The knockback angle still
feeds the later prop-response gate, including the zero-angle interaction.

Forty-four instructions remain different. Thirty-two are stack references:
retail reserves 104 bytes with the previous-position vector at +40, while the
draft reserves 80 bytes with that vector at +24. The other twelve concern a
wall-turn store/call delay slot, iterator result shift and prop-top registers
and scheduling. The unused retail stack regions lack a source-level explanation;
do not fill them with padding or dead locals. No forced reloads, patched code or
exceptional flags are used, and physics remains outside matching coverage.

The existing physics checker now runs three machines and includes each in all
full-state/event comparisons. The independent C machine executes physics with
separately linked matching terrain height, terrain probe and collision iterator
helpers. All 331 owned arithmetic/water/death/ordered-contact cases pass, as do
all 17,250 saved JP terrain updates and 20,000 saved JP contact responses.
Transforms, defeat/audio and knockback motion selection remain supplied, and
contact lists are precomputed; this is not ordinary-play validation.

Matching coverage remains 427 C functions / 251,692 text bytes in 314 units,
plus unchanged read-only/small data and six assembly functions. All thirteen
image checks, 24 tool tests and 163-file Python formatting/lint checks pass.
Continue the remaining physics source-layout boundary and high-use game/engine controllers.
Loader/preparation/camera and other drafts, recovery of the other twelve images,
SDK/boundary review and complete ordinary play remain open. The goal stays active.

Physics refinement/integrated replay was committed as `c93e2cb` (Codex). The hurt
controller's two reversed independent shifts remain unresolved. Extracting its
delay calculation retains 2,412 bytes but changes thirteen instructions; timer
helpers and difference-based comparisons introduce other changes. None is adopted.

Four game-side audio routines now match: master volume `8001674c`/56, XA archive
initialization `80016b9c`/204, track selection `80016c68`/400 and the complete
playback callback `80016df8`/500, plus its twenty-byte jump table. Their default
compiler frames are the exact 24/64/48/32 bytes. With the prior stop/resume/volume
functions, all six functions in `80016b9c..800170c0` now have matching C.

The eight-byte track structure and five playback states are named. Preserve the
search retry on pointer -1 only, initial state publication, live table after stop,
first duplicate ID, zero-end sentinel, signed request narrowing, BCD arithmetic,
double-speed extents, end-minus-one, failed-seek retry, first-position restart,
repeat/stop decision and resume from the last position. The callback retains its
four-byte copy from reply +5, whose final byte comes from saved RA beyond the
eight-byte SDK reply. The extra reset-only word at 8008ea58 remains otherwise
uninterpreted. SDK names/types are verified against read-only T1 evidence.

The existing fixture machinery now checks the complete XA path as independent C.
Twenty-five volume/archive, 22 track-selection, 383 state, five callback-mutation
cases and nineteen carried lifecycle steps pass across three machines. Complete
owned state, guards, ABI, call arguments, callback registrations and boundary-time
state agree. CD BCD arithmetic executes directly; drive/search/SPU/VSync boundaries
are supplied. The existing 84 XA controls and 1,375 streaming-audio operations pass.
This does not establish actual sound, disc timing or ordinary play.

Coverage is 431 matching C functions / 252,852 text bytes in 318 units, plus
1,898 read-only bytes, twelve small-data bytes and the unchanged six assembly
functions. All thirteen images, 24 tool tests and 164-file Python formatting/lint
pass. Inventory is 437 reviewed of 519 provisional game entries and 449 provisional
SDK entries; extent/gap/call/data-pointer boundaries are unchanged. Continue mission
sound-bank loading `80016834` and its initialization/effect-volume/reverb helpers,
then the remaining game/engine controllers. Physics/hurt and other nonmatching
bodies, other images, SDK/boundary audit and full ordinary play remain open. The
complete goal stays active.

The XA recovery was committed as `3c0a94f` (Codex). Mission sound-bank loading
`80016834`/480 and its 88-byte jump table now match, together with audio setup
`800166b4`/100, shutdown `80016718`/52, effects volume `80016784`/80 and reverb
`800167d4`/96. All five use the normal compiler profile and original frames.
T1's VAB type and setup/disposal routines provide context; T2's global ownership,
mission selection and mute/restore sequence are recovered from its instructions.
Save byte 0x0a is identified as mono_sound. SDK bindings are checked against local
named signatures and their call targets; no SDK C coverage is added.

The bank loader retains close-before-free, a live pointer reload after close,
stereo/mono selection even on unload, note 36, character/menu paths, signed-short
arguments, fatal bank-open handling, unsigned program count, sample transfer before
header-only resizing and map-specific reverb. Loading restores the current saved
effect volume after VSync; a saved zero does not issue the explicit-zero key-off.
Reverb captures the bank-presence decision before its SDK call.

`check_audio_bank.py` runs retail, rebuilt and independently linked game audio
and allocator C. All 72 volume/reverb cases, eight setup/shutdown cases, 139 bank
loads, six callback mutations and nine persistent lifecycle steps pass. Owned
memory, guards, register preservation, arguments and boundary-time state agree.
Actual formatting/free/reallocation execute. File/SPU/VSync/cleanup-registration
boundaries are supplied; no sound output, transfer timing or ordinary play is
claimed. The fixture includes failed opens and complete bank replacement/release.

Coverage is 436 matching C functions / 253,660 text bytes in 322 units, plus
1,986 read-only bytes, twelve small-data bytes and six separately counted assembly
functions. All thirteen images, 24 tool tests and 165-file Python formatting/lint
pass. Inventory is 442 reviewed of 519 provisional game entries and 449 provisional
SDK entries, with unchanged extent/gap/call/data-pointer boundaries. Continue the
remaining game/engine controllers and source-layout boundaries. Physics, hurt,
attack, camera and loader drafts, the other twelve images, SDK/boundary review
and complete ordinary-play validation remain open. The full goal remains active.

Mission sound-bank/audio setup was committed as `481b65a` (Codex). The complete
attack starter was rechecked: its eight A0/V1 differences still surround the
stealth-event lookup. Flattening the table or adding a row temporary changes
length; lookup helpers, ordinary event/character locals, counter rewrites and
nested penalty conditions retain the mismatch. None is adopted. The existing
draft remains outside matching coverage; no fixed registers or forced barriers
are introduced.

Mission item initialization `80052084`/1,412, its teardown wrapper `80052608`/32
and item-image preparation `80051f64`/288 now match. Their original 296/24/32-byte
frames match under the default compiler profile. The initializer loads the item
texture archive and builds 31 item/HUD/paper templates, optional mission-map
texture, reveal state, the 32-slot pool and 22 model instances with fallback and
shared aliases. The selection/record scalar is reused, and the notification loop
uses a signed-short empty-item value, preserving the original register/schedule
choices without additional instructions or storage.

LoadTimBundle frees the texture archive before its entries are read again for
template preparation; the initializer later frees the same pointer a second time.
Those lifetime quirks are retained. Completion times 1..59998 reveal the map;
the zero-prefix sequence case still reads the preceding record. Only 48 exploration
bytes are cleared. Models are loaded in retail order, default slots share the
shuriken instance, colored rice has five separate models, and the arrow/mine aliases
are read after the final model load. Notification tick fields and pool payload
survive reset. The nominal FreeMissionItems wrapper resets live slots without
freeing their pool or model allocations.

`check_item_resources.py` reuses the existing guarded-memory, ABI, synthetic
TIM/model, GPU, allocator, template and pool fixtures. Eighteen image cases and
37 full initialization/teardown pairs pass across retail, rebuilt and independent
C, including independent matching dependencies. Full heap/globals/guards, model
headers and instances, retained fields, ordered calls and upload payloads agree.
Cases include palette states, all character banks, sequence prefix/negative
sentinel edges, signed map paths, completion-time bounds, pre-relocated archives
and a late model-alias mutation. Actual formatting, allocation/free, relocation,
TIM parsing, templates, models and reset execute. Files/GPU remain supplied;
this is no disc, rendering or ordinary-play proof.

Coverage is 439 matching C functions / 255,392 text bytes in 324 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 166-file Python formatting/lint pass. Inventory is
445 reviewed of 519 provisional game entries and 449 provisional SDK entries;
the extent/gap/call/data-pointer boundaries remain unchanged. Continue remaining
game/engine bodies, including mission-map drawing and item controllers, alongside
the older actor/camera/loader matching boundaries. Other images, SDK/boundary
review and complete ordinary-play validation remain open. The full goal stays active.


Mission item resources were committed as `cab23b8` (Codex). Complete mission-map
drawing `80058ae0`/2,084 is now a readable draft in
`nonmatching/game.exe/mission_map.c`. It compiles to the original text size and
144-byte frame, but 123 instructions still differ in scalar register choices,
coordinate evaluation and scheduling. It is not counted as matching C. Explicit
row exploration pointers and an indexed marker loop recover the original loop
structure; no padding, register pins, volatile barriers or compiler exceptions
are used. Alternative scalar widths, region/origin locals, grouped arithmetic,
shared conversion helpers and coordinate narrowing did not resolve the boundary
and are not adopted.

The draft preserves the no-map early return, signed wrapping elapsed-tick check,
input-edge command progression, completion followed by a sentinel-driven eighth
step, bit-zero exception before completion and reset at a gap of four ticks.
It emits two draw-mode packets around 300 8x8 tiles and a player triangle, with
five possible blinking rice crosses. Explored bits, saved reveal state and command
completion all reveal cells. Each row captures its exploration pointer. Player
position is captured before work-base acquisition while yaw reloads before each
of the three direction calculations. Layer search uses signed division by ten
and an unbounded <= comparison. Scaled products wrap at 32 bits, shift right
arithmetically and narrow to packet coordinates without clipping. Marker colors,
positions, map selection and tick are read at their original boundaries.

`check_mission_map.py` reuses the guarded-memory/ABI, packet and scalar-geometry
fixtures. All 500 returning cases pass across retail, rebuilt and independently
linked draft plus matching movement C: 165 original-table/floor/marker cases,
55 arithmetic/truncation/output-alias cases, 274 command/input/tick-wrap cases
and six boundary mutations. Three too-low positions are stopped at the first
record read past the supplied layer table, with identical partial packets and
state; they are not treated as successful returns. Twenty-two carried command
steps also pass, retaining state through completion, sentinel progression,
no-map return, reopening, timeout and wrong-input reset. Packet bytes, DMA links,
work cursor, complete owned globals/guards and normal-return ABI are checked.
SDK packet setup, work-base access and trigonometry execute. Supplied boundary
mutations exercise captured position/arrow color and later live yaw/marker/tick
reads. No raw input framework, rendered pixels or ordinary-play proof is added.

Matching coverage remains 439 C functions / 255,392 text bytes in 324 units,
plus 1,986 read-only bytes, twelve small-data bytes and six separately counted
assembly functions. All thirteen image builds, 24 tool tests and 167-file Python
lint/format checks pass. Inventory counts and the existing extent/gap/call/data-
pointer boundaries are unchanged. Continue remaining game/engine recovery and
this map-drawing source-layout boundary, alongside actor/camera/loader drafts.
The other twelve images, SDK/boundary audit and complete ordinary-play validation
remain open. The full goal stays active.

Mission-map drawing and its packet/state fixture were committed as `53ae8de`
(Codex). Another review of the grenade, smoke-bomb and sleeping-bomb controllers
leaves the same three gravity/bounce scheduling instructions different. Ordinary
scalar widths and inline helpers retain that difference; other helper forms and
aggregate vector construction change the extent/register allocation. None is
adopted. Their behavior-checked drafts remain outside matching coverage.

Background creation `8001798c`/804, drawing `80017cb0`/40 and disposal
`80017cd8`/92 now match in one 936-byte C unit, with the original 48/24/24-byte
frames and normal compiler profile. GsCELL and GsMAP layouts are verified against
T1 SDK declarations and T2 accesses. The constructor owns four allocations: the
36-byte background, 16-byte map, eight-byte texture cells and two-byte indices.
It retains signed dimension/center arithmetic, signed-short cell-count/index
narrowing, 16-pixel cells, unmasked mode arithmetic and palette reads after
texture-page setup. Empty grids still allocate their two empty arrays. Allocation
failure enters the existing fatal path without partial cleanup. Drawing narrows
priority to unsigned short and reads the current ordering table. Disposal releases
cells, indices, map and background, reloading the map pointer between calls.

`check_backgrounds.py` runs retail, rebuilt and independently linked background
and allocator C, with actual GetTPage/GetClut execution and a supplied GsSortBg
submission boundary. All 61 construction/drawing/disposal cases pass, including
eight partial-construction allocation failures. Ten signed/narrowed drawing
priorities and seven allocator/SDK/free boundary mutations also pass. The checks
cover zero grids, large grids, signed dimension/count edges, texture-page
boundaries, unusual mode shift counts, allocation slack, late palette/map reads
and disposal after a live map-pointer change. Complete owned heap, globals,
descriptors, padding, guards, allocation chains, call order and returning ABI are
checked. No GPU rendering or ordinary-play validation is claimed.

Coverage is 442 matching C functions / 256,328 text bytes in 325 units, plus
1,986 read-only bytes, twelve small-data bytes and six separately counted assembly
functions. All thirteen image builds, 24 tool tests and 168-file Python lint/format
checks pass. Existing graphics checks also pass: 48 TIM/palette cases, fifteen
sprite cases, six bundles and two loading-screen sequences. Inventory is 448
reviewed of 519 provisional game entries, plus 449 provisional SDK entries, with
one extent conflict, one gap, 37 unresolved call targets and 329 unresolved data
pointer targets. Continue remaining game/engine recovery and the existing
actor/camera/item/map/loader matching boundaries. Other images, SDK/boundary audit
and complete ordinary-play validation remain open. The full goal stays active.

Background creation/drawing/disposal was committed as `602c40e` (Codex).
The model-color table draft was reviewed again; its unexplained retail frame
remains unresolved and no padding or artificial storage is added. The adjacent
remaining audio helper `800170c0`/156 now matches as GetXaSignalLevel, with its
original 24-byte frame under the normal compiler profile. Narrowing the variable
return arm explicitly to short preserves the original conditional return sequence.

The function calls SpuReadDecodedData with mode five and the global buffer at
`800935c0`. Its boolean result selects the opposite 256-sample half of the first
512 signed halfwords. It sums the absolute values of sixteen samples at offsets
0,4,..60 within that half, divides by 1,024 and caps the result at 99. The -32768
sample is widened before absolute value and contributes 32,768. The SDK routine
is identified by all 99 fixed bytes of its local PsyQ signature and by its T2
mode dispatch, DMA request and status-bit return; this adds no SDK C coverage.

`check_xa.py` now also runs 1,108 signal-level cases across retail, rebuilt and
independent C. Both returned halves, every position in the first 512 samples,
signed extremes, rounding/cap edges and mixed buffers pass. A permanent read
observer checks the exact sixteen addresses and signed-halfword access sizes.
The supplied SDK call replaces the decoded buffer at the call boundary; complete
buffer/globals/guards, call arguments, return value and preserved ABI agree.
Existing XA checks still pass: 25 volume/archive cases, 22 track selections,
383 state transitions, five callback mutations and nineteen carried lifecycle
steps. Decoded sample delivery, SPU/CD hardware and DMA timing remain supplied;
there is no audible-output or ordinary-play claim.

Coverage is 443 matching C functions / 256,484 text bytes in 326 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 168-file Python lint/format checks pass. Inventory is
449 reviewed of 519 provisional game entries and 449 provisional SDK entries;
the extent/gap/call/data-pointer boundaries remain unchanged. Continue remaining
game/engine source recovery and existing matching boundaries, followed by other
images, SDK/boundary review and ordinary-play validation. The full goal stays active.

Decoded CD signal level was committed as `8ad570e` (Codex). The corpse-reaction
register permutation was revisited. Declaration/assignment order, scalar widths,
a separate distance local and explicit callback capture/selection still leave
mismatches; restricting coordinate calculation to its phase changes the extent.
No variant is adopted. The existing 760-byte draft remains behavior-checked but
nonmatching, without register pins, dead storage or compiler-only scaffolding.

The complete mission-results function `8006343c`/3,972 now has a readable draft
in `nonmatching/game.exe/mission_results.c`. It emits 3,984 bytes with the correct
736-byte frame. Its companion number renderer `800643c0`/212 is drafted in
`result_number.c`, emitting 216 bytes with the correct 32-byte frame. Source
selection/register/scheduling differences remain; neither adds matching coverage.
The SDK framebuffer transfer bindings are verified against their individual
PsyQ signatures, and the seven two-byte rank rewards retain original data ownership.

Results first copy all 240 screen rows to the other page, replacing every RGB555
pixel with half its largest channel and clearing the high bit. Nonzero mode then
returns without changing progression. Normal mode preserves palette edits,
background/number/rank resource order, displayed statistics, signed-short score
wrapping, detection adjustment, sequence 207/211 exceptions, rank clamping and
rank-then-time best-record selection. It opens the next record even at the end of
the three character tables, retains low-rank rejection sampling (including stock
index 21), high-rank reward saturation policy, carried inventory return, global
rank-count item unlocks and character/all-grand-master flags. The results input
latch retains retail's uninitialized caller-held S7 value on the first poll.

`check_mission_results.py` reuses the existing JP results oracle and fixture
machinery. All 600 saved score/record/reward cases pass with exact formatting
inputs, RNG order, summaries, complete owned save state and guards. As in the
historical recorder, retail enters the score phase and skips presentation; the
same source region is compiled separately for this replay. Its scope is explicit
and does not stand in for complete-entry validation.

Twenty additional complete calls execute retail, rebuilt and independently linked
results/number C. They cover both framebuffer pages, early-return mode bounds,
all 65,536 input pixel values, all four input exits, initial held input and an
explicit zero caller latch. Entire framebuffer rows, source/palette bytes, sprite
and background state, buffer globals, resource/drawing call order, record/reward
state, guards and returning ABI agree. Twenty-two number cases cover all nonzero
byte values, spaces/signs, early NUL, height/coordinate wrapping and callback-time
sprite-pointer/text changes. Base V is captured once and restored through the live
sprite pointer; X advances after every character, including spaces.

TIM parsing, image preparation, formatting, RNG and the number bodies execute.
File/resource allocation, GPU submission/transfer, sound, pad/VSync and final
presentation remain supplied boundaries. No actual pixels displayed, hardware
transfer timing or ordinary-play proof is claimed. All thirteen builds, 24 tool
tests and 169-file Python lint/format checks pass. Matching coverage remains
443 C functions / 256,484 text bytes in 326 units, with unchanged C data,
assembly totals and inventory boundaries. Continue these source-layout differences
and remaining game/engine bodies, followed by all other images/modules, SDK/boundary
review and ordinary-play validation. Unbounded sequence/reward searches also
remain a validation boundary. The complete goal remains active.

The mission-results drafts and evidence were committed as `cf5abc5` (Codex).
The complete mission-failure screen `80064494`/552 now matches in
`src/game.exe/mission_failure.c`, including its 80-byte frame. It retains the
character image path, black background state, sound-bank/XA setup, initialized
input latch, input-release/fade gates and three exact exit values. The signed
30-times-timeout comparison runs before input and can interrupt fade-in; its
machine arithmetic wraps. Input does not restart the timer, and a selected exit
cannot be replaced by later input or timeout changes. Fade-out's last level is
submitted before cleanup without an additional background draw. Resource release,
final presentation, XA stop and sound-bank unload preserve their retail order.

`check_mission_failure.py` passes 107 complete calls across retail, rebuilt and
independently linked failure/background/allocator C. It reuses the existing
background, guarded-memory, TIM/palette and ABI fixtures. Cases cover character
suffix selection and adjacent indices, all exits, initial/fade-spanning held keys,
combined buttons, high return bits, timeout multiplication/tick overflow, equal
versus exceeded deadlines, supplied zero/one/three-tick schedules and five live
boundary mutations. Entire heap/save/image/global state and guards, allocation
and drawing/resource call order, final result and returning ABI agree.

Formatting, TIM parsing/preparation, background construction/drawing/disposal and
allocation/free execute. Files, GPU submission, fade rendering, audio, pad and
presentation ticks remain supplied. The existing campaign checker also passes
399 owned transitions, 37 event-wrapper cases and all 483 saved JP routes with its
original phase boundaries. No ordinary-play or integrated captured retry proof
is inferred from these isolated calls.

Coverage is 444 matching C functions / 257,036 text bytes in 327 units, plus
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 170-file Python lint/format checks pass. Inventory is
450 reviewed of 519 provisional game entries and 449 provisional SDK entries,
with one extent conflict, one gap, 37 unresolved calls and 329 data pointers.
Continue remaining mission/game/engine bodies and the recorded nonmatching
boundaries, then the other twelve images, SDK/boundary review and ordinary-play
capture/replay. The complete goal stays active.

The failure-screen recovery was committed as `7ba2aa1` (Codex). Complete
introduction `80062b90`/1,660 and movie-sequence `8006320c`/512 now match as readable
C, including their 176/312-byte frames and the introduction's 40-byte switch
table. The recovered source preserves the original caller-held input registers,
unhandled introduction resource choices and live movie frame limits. New names
bind the original image/audio/movie paths and tables without importing their data.
Movie overlay entry points are verified against the original loaded module, and
GsInitGraph2's individual PsyQ signature matches; neither adds module/SDK C coverage.

The introduction retains title slicing/UV/pivots, its two-sprite fade, missing-track
and early-exit subtitle leak, the XA-ready wait, exact sixteen-column tick triggers,
signed ages/positions and byte falloff, narration fades and cleanup. A one-poll
abort on the first narration tick sets fade to zero and requires another exit
trigger. Subsequent audio completion can overwrite an earlier abort result. Both
quirks are now directly checked against retail. The movie handler retains its
zero-length bypass, first-frame/negative-frame decoder skip, release-gated skipping,
ungated abort, live resource/count reads, target arithmetic and graphics/map-memory
restoration after stream teardown.

`check_introduction.py` replays all 49 existing JP traces / 36,516 drawing snapshots
and adds 195 owned cases: 141 title/resource/caller-state cases, 49 narration/audio/
tick/text-width cases and five live mutations. Retail, rebuilt and independently
linked C agree on complete supplied sprites, column state, save/globals/guards,
resource lifetime/call order, presentation records and returning ABI. Replay keeps
the historical recorder's supplied clock convention; owned checks separately
cover interval-four tick changes, readiness waits, arithmetic edges and live column
mutations. Formatting and column clearing execute; resources, drawing, XA and input/
presentation are supplied. The unbounded XA wait/table search remains in source.

`check_movie_sequence.py` passes 229 complete calls: 165 resource/frame-limit edges,
52 input/caller-latch/negative-frame cases and twelve callback mutations. Actual
formatting and map-storage initialization execute across retail/rebuilt/independent
movie and map-storage C. Full map memory, published pointers/resident state, save/
globals/guards, calls and preserved ABI agree; memory clearing, module/decoder,
audio, GPU, pad and presentation remain supplied boundaries. Existing campaign
checks still pass 399 owned transitions, 37 event-wrapper cases and 483 saved routes.
No actual playback or ordinary-play completion is claimed.

Coverage is 446 matching C functions / 259,208 text bytes in 329 units, 2,026 C
rodata bytes and twelve sdata bytes. Six reviewed assembly functions remain
separate. All thirteen images, 24 tool tests and 172-file Python lint/format checks
pass. Inventory is 452 reviewed of 519 provisional game entries and 449 provisional
SDK entries, with unchanged extent/gap/call/data-pointer boundaries. Continue the
remaining mission/game/engine bodies and nonmatching drafts, then all other images,
SDK/boundary review and ordinary-play capture/replay. The complete goal stays active.


Introduction/movie recovery was committed as `6248d5e` (Codex). The complete
mission-loading glyph routine `800627ac`/996 now matches as readable C, including
its 120-byte frame. Its sixteen-pixel row buffer is verified from instructions,
and the user's KUJI.TIM confirms nine 16-by-16 direct-color glyphs. Cached loading,
fixed glyph/row strides, RGB555 high-bit clearing and half-maximum grayscale,
first-contiguous-run cropping, even upload alignment and both framebuffer pages
are preserved. Step zero recursively draws the eight gray glyphs; negative steps
free and clear the cached image. Missing-image and oversized-width behavior is
left unchecked as in retail.

`check_mission_loading.py` passes 730 supplied cases plus two complete loading
lifecycles using the user's actual image, across retail, rebuilt and independently
linked loading/allocator C. It covers every 16-bit pixel word in both conversion
modes, dimensions/input/page edges, palette/direct TIM parsing, odd-width stale
row words, cache reuse, repeated/unknown/interior cleanup and eight live mutations.
Complete upload arguments/bytes/row snapshots, local and heap/global state/guards
and returning ABI agree. Three missing-image cases stop at the unchecked parser
argument; widths above sixteen remain an unexecuted stack-overwrite boundary.
TIM parsing and allocator free execute; file acquisition/allocation, GPU transfer
and synchronization are supplied. No actual displayed pixels or ordinary play
are claimed.

Coverage is 447 matching C functions / 260,204 text bytes in 330 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 173-file Python lint/format checks pass. Inventory is
453 reviewed of 519 provisional game entries and 449 provisional SDK entries;
one extent conflict, one gap, 37 unresolved calls and 329 data-pointer targets
remain. Continue the remaining game/engine nonmatching bodies and boundary audit,
then the other twelve
images, SDK recovery and ordinary-play capture/replay. The full goal stays active.

Mission-loading recovery was committed as `4d73e0a` (Codex). The complete
GAME.EXE entry at `80066244`/360 is now reconstructed in
`nonmatching/game.exe/main.c`. All instructions agree except six stack accesses
and adjustments: the current compiler reserves 24 bytes against retail 32.
The draft has no padding, register pins or other compiler-only scaffolding and
remains outside matching coverage. The neighboring `ClearGameVram` at
`800663ac`/100 matches exactly, preserving display disable/sync, the 960-by-512
black clear, final sync and display enable.

Main retains the compiler-emitted runtime constructor call, engine initializer
order, equipment byte reset, ten pad/VSync pairs, live saved selection and the
resume flag's consecutive-record scan. The scan ignores next-record links and
wraps its signed-short sequence index. Main runs the campaign, clears VRAM again
and launches MENU.EXE with a null callback, returning zero if launch returns.
The new SDK callback-reset binding matches its individual local PsyQ signature.

`check_game_entry.py` reuses campaign and owned-state/ABI fixtures. All 497 cases
pass across retail, rebuilt and independently linked main/campaign/clear C:
198 saved selection/runtime-guard combinations, 259 kind masks/linear scans,
twelve unchecked selection indices, eight signed sequence bounds, one scan wrap,
eight live mutations, six campaign outcome cases, two bounded unterminated scans
and three standalone clears. Constructor dispatch and campaign routing execute;
engine initialization, phase bodies, pad/VSync, GPU and launch are supplied.
Complete guarded save/global/table state, scan read addresses, ordered boundary
snapshots and returning ABI agree. The two unterminated scans stop at their eighth
read and do not claim termination or returned ABI. No boot or ordinary-play
completion is inferred.

Coverage is 448 matching C functions / 260,304 text bytes in 331 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 174-file Python lint/format checks pass. Inventory is
454 reviewed of 519 provisional game entries and 449 provisional SDK entries;
the extent/gap/unresolved-call/data-pointer boundaries remain unchanged. Continue
remaining game/engine bodies and matching differences, then other images/modules,
SDK/boundary review and ordinary-play capture/replay. The complete goal stays active.

The game-entry draft and matching VRAM clear were committed as `5e41aac`
(Codex). Six retained actor-placement/route utilities now match another 1,012
bytes: placement insertion `80039268`/160, group restart `80039308`/80,
nearest-placement query `80039854`/328, route-slot search `80039e4c`/68,
route-point append `80039eec`/344 and thinking-field assignment `8003a28c`/32.
They reuse the existing placement/route types and verified slot, reset, collision
and SDK math helpers. No private decompiler body or T1 function is substituted.

Insertion retains actor-index payload and ordered aliased source reads. Nearest
search captures the camera actor's position once, wraps squared arithmetic and
keeps the first strictly closer slot. Route allocation skips slot zero and retains
the free slot's count. Append preserves the complete four-word copy followed by
live count reads for action, wait and count update; a negative count can overwrite
the route header and redirect later stores. Group restart frees/recreates patrols,
enables collision for each returned actor and clears the alert timer last.

`check_actor_placement_edit.py` passes 602 cases and sixteen carried operations
across retail, rebuilt and independent C. Slot exhaustion, field/index edges,
overlapping inputs/output, route count/header aliases, fixed and randomized
wrapped distances, first ties and live callbacks agree on complete guarded state,
SDK square-root inputs, calls, returns and ABI. Actual slot searches and SDK
SquareRoot0 execute; the exhaustion debug menu is supplied. The existing lifecycle
checker passes 254 cases and sixteen actual construction/reset/restart/removal
steps, including collision-enable order and retained patrol ownership. These
isolated calls do not establish mission participation, editor UI or ordinary play.

Coverage is 454 matching C functions / 261,316 text bytes in 337 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 175-file Python lint/format checks pass. Inventory is
460 reviewed of 519 provisional game entries and 449 provisional SDK entries;
the extent/gap/call/data-pointer boundaries remain unchanged. Continue the
remaining game/engine bodies and nonmatching controllers/loaders, followed by
other images/modules, SDK/boundary review and ordinary-play capture/replay. The
full goal remains active.


The placement/route utilities were committed as `3331ea6` (Codex). Complete
actor-layout import `8003999c`/732 and export `80039c78`/468 now match as readable
C. Import preserves remove-before-read and copy-before-free ordering, cached
player versus live global accesses, position/yaw/health/pad reset, weapon/motion/
camera calls, and forty per-slot live map/character kind scans. Accepted actors
are recreated with thinking and collision disabled. Route ownership is retained;
player home is not reset. Export uses Actors[0]'s home, preserves ordered copies
and rejects capacities below 3,616 using a signed comparison.

`check_actor_layout.py` passes 181 policy/alias/live-state cases, 168 imports from
all 56 JP layout files across three characters, and fourteen actual carried
actor/model/patrol/allocation lifetime steps. Complete guarded state, ordered
boundary snapshots, kind-table reads and returning ABI agree across retail,
rebuilt and independent C. Two unbounded scans stop at their twenty-fourth read
and claim no return. Policy cases execute formatting, memset and allocator free;
actor/camera/error callbacks are supplied. Integration executes actor replacement,
collision and resource lifetimes, with camera and terminal equip supplied. Full
3,616- or 7,000-byte disc files are owned/freed while only the first 3,616 bytes
are consumed. Ordinary gameplay and editor participation remain unproved.

Coverage is 456 matching C functions / 262,516 text bytes in 339 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 176-file Python lint/format checks pass. Inventory is
462 reviewed of 519 provisional game entries and 449 provisional SDK entries;
one extent conflict, one gap, 37 unresolved calls and 329 data-pointer targets
remain. Continue the remaining game/engine bodies and nonmatching controllers/
loaders, then other images/modules, SDK/boundary review and ordinary-play capture/
replay. The complete goal stays active.


Actor-layout import/export was committed as `24aad3f` (Codex). ConsumeActorItem
`80051aec`/140 now matches, using an integer inventory index and a byte item
identifier to recover the retail load/copy/register allocation. The source moves
from nonmatching into the exact build. High-bit rejection, unchecked indices below
128, grapple quantity retention, live active selection and player-only empty
sound are unchanged. No compiler-only padding, register pins or barriers are used.

The existing item checker now uses three separate retail/rebuilt/independent-C
machines and compares every replay state. All 3,072 inventory/refund cases,
1,764 item-entry cases and 25,400 existing JP consumption/entry records pass.
Real motion/overlay selection executes with the existing tangent/contact/audio
boundaries. These remain instruction/state checks, not ordinary-play capture.

ClampInt `8002f604`/36 has a complete readable draft. Its lower-first tests use
signed interpretations of wrapped differences, preserving reversed-bound and
extreme-value behavior instead of mathematical clamping. The current draft
emits forty bytes; simpler conditional forms emit thirty-two against retail's
thirty-six. It remains outside matching coverage. The geometry checker passes
2,752 owned arithmetic cases across retail, rebuilt and independent draft,
including full-word random and signed-boundary triples, no memory writes and
preserved ABI. Existing geometry checks also pass. No independent clamp draft is
substituted into whole-game callers yet.

Coverage is 457 matching C functions / 262,656 text bytes in 340 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 176-file Python lint/format checks pass. Inventory is
463 reviewed of 519 provisional game entries, plus 449 provisional SDK entries;
the extent conflict, gap, 37 unresolved calls and 329 data-pointer targets remain.
Continue the remaining game/engine controllers and loaders, their exact-code
boundaries, other images/modules, SDK review and ordinary-play capture/replay.
The complete goal stays active.


Item consumption and the wrapped-clamp draft were committed as `157e933`
(Codex). Two retained model helpers now match another 320 bytes:
FreeOwnedModelPair `8005087c`/148 and SetModelFaceBlendMode3 `80050910`/172.
The cleanup frees two contiguous one-part models' faces, vertices and headers,
then their shared outer allocation, preserving all live header reloads and the
outer-only null guard. The face helper sets or clears texture-page bits 0x60
using a signed-short mode/index/count and live model/header/face pointers.
No direct JAL/address-word references are found in the thirteen images; indirect
use remains unresolved, and ordinary mission participation is not inferred.

The existing remnant checker passes its original 71 complete resource cases,
23 new paired cleanup/alias/live-pointer cases and sixty face-loop cases. The
latter cover every 16-bit texture-page word in both modes, maximum positive
short counts, negative/zero counts, mode truncation and aliases that redirect
pointers or grow/stop the traversal. Actual allocator cleanup, guarded heap and
all surviving fields, release order and ABI agree across retail, rebuilt and
independently linked C. These remain CPU/resource checks, not GPU or ordinary-play
validation.

Coverage is 459 matching C functions / 262,976 text bytes in 342 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 176-file Python lint/format checks pass. Inventory is
465 reviewed of 519 provisional game entries and 449 provisional SDK entries;
the extent conflict, gap, 37 unresolved calls and 329 data-pointer targets remain.
Continue the remaining game/engine bodies, controller/loader matching boundaries,
other images/modules, SDK/boundary review and ordinary-play capture/replay.
The complete goal stays active.


Paired model cleanup and face blending were committed as `d9815e4` (Codex).
Three more item/rendering functions now match 740 bytes: PlaceActorHealingRice
`80059304`/460, ActivateItemPickup `800594d0`/12 and DrawWorldLine
`80047438`/268. The rice constructor preserves the hand attachment's four-word
copy, yaw/movement sequencing, forward terrain probe and unchecked fallback
height, without introducing collision registration. Handler 19 changes only the
handler halfword to 24. The line helper preserves narrowed endpoint differences,
three-point projection, signed shifted depth, endpoint-only inclusive culling
and two full packed colors before blend-5 submission.

All thirteen images were scanned for aligned direct-call and address-word
references. No constructor reference was found; the activation handler is at
ItemHandlers[19], and the line helper has a JAL at `800d32dc` in game/event.bin.
That call passes the same position as both endpoints. Names remain descriptive;
no ordinary-play participation is inferred for the retained constructor.

The existing item/motion/owned-state fixtures support 152 new rice-placement
cases and 98 carried creation, handler-change, oldest-item recycling and release
steps. These cover actual pool ownership and scalar SDK movement, signed-edge
coordinates, missing/water terrain, live world/yaw/velocity/position changes,
full guarded records and ABI. The existing geometry checker retains its 778
previous cases and adds 327 world-line cases across retail, rebuilt and
independently linked C: zero/overlapping segments, signed narrowing, negative
and zero depths, inclusive screen limits, full colors and a changing depth
limit. Transform setup executes; terrain/world attachment, projection and final
line submission remain supplied boundaries. These are CPU checks, not rendering
or ordinary-play proof.

Coverage is 462 matching C functions / 263,716 text bytes in 344 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 177-file Python lint/format checks pass. Inventory is
468 reviewed of 519 provisional game entries and 449 provisional SDK entries;
the extent conflict, gap, 37 unresolved calls and 329 data-pointer targets remain.
Continue remaining game/engine bodies and large controller/loader matching
boundaries, then the other images/modules, SDK review and ordinary-play replay.
The complete goal stays active.


Healing-rice placement/activation and event world lines were committed as
`06f1597` (Codex). Four more retained item functions now match another 492 bytes:
DrawItemYXZ `8005b53c`/288, SpawnPoisonArrow `8005c27c`/68,
SpawnNonWeaponArrow `8005c2c0`/68 and SpawnPoisonSpearTrap `8005caac`/68.
The drawing path preserves the existing item/root copies and repeated table
lookups but uses YXZ part rotation. The launch wrappers execute the complete
arrow/spear constructors, then use the returned object's signed collider index
to replace flags with 0x505a or 0x1056. Poison naming follows the already
recovered damage dispatcher; non-weapon refers specifically to the absent
0x4000 collision flag. All thirteen images have no aligned direct-call or
address-word references to these four entries; indirect use remains unresolved.

The existing item-motion checker passes all 412 motion cases and 28 cases for
each drawing order. Four new alias cases per order preserve the original
six-chunk root copy and show that overwriting a slot's item identifier redirects
subsequent model selection. Both drawing orders execute their actual SDK matrix
routines; final model submission remains supplied. The existing arrow/spear
checkers add sixty arrow-variant and thirty spear-variant cases with actual
constructors, allocation, RNG and normalization/basis math. Fire-arrow sentinel
selection, aliased inputs and post-return collider indices -1/0/1/63 preserve
complete guarded state and ABI. Existing arrow checks (42 launches, 111 controls,
9 embedded updates, 532 carried steps) and spear checks (28 launches,
151 controls, 117 carried steps) still pass, including their 8/3 SDK exceptions.
These are bounded CPU checks; no ordinary-play claim is added for these retained
entries, and the existing private replay captures do not establish their use.

Coverage is 466 matching C functions / 264,208 text bytes in 347 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 177-file Python lint/format checks pass. Inventory is
472 reviewed of 519 provisional game entries and 449 provisional SDK entries;
the extent conflict, gap, 37 unresolved calls and 329 data-pointer targets remain.
Forty retained nonmatching drafts and seven other provisional game entries
remain outside reviewed coverage. The latter include three no-op/zero-return
entries, the full-health copy at `8005a208` and retained diagnostics. Of these,
`80053534` is confirmed as ItemHandlers[28]; the other three small entries have
no aligned call/address-word references in the thirteen-image scan. Continue
these bodies, controller/loader matching, the other images/modules, SDK review
and ordinary-play capture/replay. The complete goal stays active.


Item rotation/projectile variants were committed as `25171e5` (Codex). The
complete grenade `80055d90`/800, smoke-bomb `80057870`/656 and sleeping-bomb
`80059f40`/712 controllers now match. In their shared bounce block, updating
horizontal X then horizontal Z before reflecting vertical Y resolves the three
remaining scheduled instruction words. State halving and gravity assignment
retain their source positions. No padding, register pins, barriers, special
compiler options or instruction changes are used. All three readable bodies
move from `nonmatching/` into the exact build, adding 2,168 text bytes.

The existing three-machine checkers now compile the matching source paths.
Grenade checks pass 75 launches, 591 controls and fourteen carried lifetime
steps; smoke checks pass 167 launches, 507 controls and 252 carried steps;
sleeping-bomb checks pass 77 launches, 432 controls and 312 carried steps.
Their 12/2/14 original SDK exceptions remain matched. Replay passes all 1,005
grenade, 1,007 mine, 925 smoke and 1,600 sleeping-bomb JP records with actual
terrain/motion and item/collision ownership. Complete guarded state, ordered
boundary calls, RNG and ABI agree. World attachments and final effects/drawing/
audio remain supplied boundaries; this is instruction evidence, not ordinary play.

Coverage is 469 matching C functions / 266,376 text bytes in 350 units, with
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 177-file Python lint/format checks pass. Inventory is
475 reviewed of 519 provisional game entries and 449 provisional SDK entries;
one extent conflict, one gap, 37 unresolved calls and 329 data-pointer targets
remain. Thirty-seven nonmatching drafts and seven other provisional game entries
remain outside reviewed coverage.

Mission preparation's additional ordinary local-record, pointer, field and return
forms still fail to match its five epilogue scheduling words; the existing draft
is retained. Startup does not establish conventional argc/argv inputs before
calling main, so those parameters do not justify its eight-byte frame difference.
Continue the remaining game/engine controllers and loaders, then other images,
SDK/boundary review and ordinary-play capture/replay. The complete goal stays active.


Matching bomb controllers were committed as `ee8b776` (Codex). Follow-up
matching trials leave the map loader and attack starter unchanged. For
LoadMissionMap, signed/unsigned header-count locals, count-store placement,
dimension temporaries, product order and loop-counter initialization order do
not resolve its three-word schedule. Loading local short Z then Y dimensions
reduces the comparison to two differing words but still does not match; no
additional locals are retained. Counting bytes after removing the twelve-byte
header changes the shift/subtract order rather than reproducing retail.

For StartCurrentActorAttack, reusing the existing health/speed/direction/action/
index locals for character selection, expressing the penalty gate as a range,
and assigning the table pointer at different source boundaries do not resolve
the eight A0/V1 differences. Some variants change the frame or other registers;
none replaces the behavior-checked draft. Next work remains the game/engine
controllers and loaders, with these unresolved boundaries kept explicit.


The complete LoadFilePack `8001515c`/240 draft is now tracked in
`nonmatching/game.exe/file_pack_load.c`; the earlier candidate existed only in
ignored scratch storage. It preserves null-only release, abandonment on named
replacement or the -1 sentinel, retained size on failure, short existence/result
narrowing, the wrapped unsigned 16 KiB reserve test, live metadata and count
loads, and unconditional base-plus-four relocation. All instructions other than
the eight stack-frame references match. The 32-byte C frame still differs from
retail's 112 bytes; the extra eighty bytes have no observed access and are not
recreated with padding. It adds no matching coverage.

`check_file_pack_load.py` reuses the guarded-state, allocator, volume and ABI
fixtures. Sixty-six ownership/gate/relocation cases and eighteen carried
load/lookup/release steps pass retail, rebuilt and independently linked loader/
lookup C. Actual allocator query/allocation/free and packed lookup execute.
Cases include unsigned reserve underflow, negative counts, short return narrowing,
wrapped offsets, callback-time metadata changes, pointer/count aliases with the
global pack record and repeated relocation of the same buffer. Replacing or
forgetting a pack retains the original abandoned allocations.

All 302 complete JP CAB files in the game/map pack directories (105/197) also
pass allocation, relocation and release on all three machines. Whole owned heap,
payloads, guards, ordered boundary snapshots and returning ABI agree. File
existence/acquisition are supplied boundaries; no CD timing or ordinary-play
claim is made. GAME.EXE has eight direct callers, and game/event.bin has another
at `800d1d70`. Asset bytes stay outside Git.

Coverage remains 469 C functions / 266,376 text bytes in 350 units, plus the
unchanged C data and six separately counted assembly functions. All thirteen
images, 24 tool tests and 178-file Python checks pass. There are now 38 tracked
nonmatching drafts and six other provisional game entries: the two retained
placement diagnostics, three no-op/zero-return entries and the full-health copy.
The source inventory still has 475 reviewed of 519 game entries and 449 SDK
candidates; the extent/gap/call/data-pointer boundaries are unchanged.

Save-state initialization was also rechecked. A used record-time local resolves
its two constant-load scheduling words, while natural pointer/index loops still
do not match its backward byte-clear loop. No trial replaces the existing draft.
Continue game/engine recovery and matching, then all other images/modules,
SDK/boundary review and ordinary-play capture/replay. The complete goal stays active.

Follow-up review: splitting downed recovery into a complete inline phase with
actor/delay/motion arguments still leaves Hurt's two shifted-comparison words
different; the draft is unchanged. The known 1,012-byte inventory gap is the
distinct DebugMenu body at `80014af0..80014ee4`, reached by SystemOut and the
route-allocation error path. Its entries are eight-byte value/text pairs (return
reads word zero, rendering reads the pointer at +4). This also establishes the
output layout for the two retained placement diagnostics at `8003a044` and
`8003a1a8`. Recover these engine paths and their boundary evidence alongside the
remaining controller/loader matching work; the provisional 519 count excludes
that gap and is not a final function denominator.

The two retained placement diagnostics now match: FormatActorRoute
`8003a044`/356 and SetActorPlacementMenuText `8003a1a8`/228, plus their
twenty-byte action-pointer initializer. Separate zero-based point and one-based
output-row indices preserve the format loop without compiler-only scaffolding.
The shared DebugMenuEntry definition exposes the eight-byte value/text layout;
the existing route-error object is correctly declared as an array, including its
terminator, so the compiler preserves the original addressing.

The existing instruction/owned-state machinery now checks 306 route cases and
407 menu-label cases against retail, rebuilt and separately linked C. Actual
SDK sprintf executes. Signed division and indices, live route counts and string
changes, all action labels, out-of-range thinking nibbles, first matching actor
definitions and overlapping outputs preserve full guarded state and ABI. A
missing definition passes an intervening -1 record and reaches the explicit
owned-memory stopping boundary. All thirteen images have no aligned JAL or
address-word references to either retained entry; indirect use remains unresolved.
These are bounded CPU checks, not ordinary-play or editor UI evidence.

All thirteen image checks, 24 tool tests and 179-file Python checks pass.
The existing placement-edit checker also passes 602 cases and sixteen carried
steps, and the system checker retains seven launch sequences and four complete
save initializations.

Coverage is 471 matching C functions / 266,960 text bytes in 351 units, with
2,046 bytes of C rodata, twelve small-data bytes and the unchanged six assembly
functions. Inventory is 477 reviewed of 519 provisional game entries, with the
same 449 SDK candidates, extent conflict, DebugMenu gap and unresolved targets.
Thirty-eight tracked nonmatching drafts and four other provisional game entries
remain. Continue the debug-menu body and remaining game/engine matching work,
then other images/modules, SDK review and ordinary-play capture/replay. The
complete goal remains active.

The placement-menu helpers were committed as `221e8d2` (Codex). The complete
DebugMenu `80014af0..80014ee4` body is now retained in nonmatching C. Its font
setup, nullable entries, eight-title selection cache, twenty-row rendering,
direction/page scrolling, held-input repeat, release wait and signed result
agree with JP instructions. It compiles to 1,064 bytes with the original
64-byte frame; register allocation and control-flow scheduling still differ
from the 1,012-byte original. Natural loop forms were explored, but no
compiler-only scaffolding or partial instruction replacement is retained.

The existing owned-state/ABI fixture passes 278 menu cases and twenty carried
visits on retail, rebuilt and independently linked draft C. SDK strncmp/strncpy
execute. Checks cover empty/null entries, negative and wrapped selections,
eight-byte title collisions, replacement cursor overflow, overlapping copies,
scroll limits, input narrowing, held-button changes, combined buttons, release
waits and callback-time mutations. The final result is read after the last
presentation callback. Font output, presentation, pad samples and VSync are
supplied boundaries; this is not ordinary-play or rendered-menu evidence.

The independently reviewed body boundary is now in the reference inventory,
closing its previous 1,012-byte gap. There are 520 provisional game entries,
478 reviewed boundaries and 449 SDK candidates. The reviewed boundary count
now includes this one nonmatching draft; it must not be treated as matching C.
The automatic SystemOut extent still conflicts because spim merged the two
bodies; 36 call targets and 329 data-pointer targets remain without entries.
Matching coverage stays 471 C functions / 266,960 text bytes in 351 units,
with unchanged C data and assembly counts. There are 39 tracked nonmatching
drafts, including DebugMenu, and four other provisional game entries.

All thirteen images, 24 tool tests and 180-file Python checks pass. Continue
the game/engine matching boundaries and remaining bodies, then game overlays,
the other executables/modules, SDK review and ordinary-play capture/replay.
The complete goal remains active.

The complete mission map loader `800482f4..80048e5c` now matches all 2,920
bytes. Naming the six signed halfword fields in MapLayoutHeader and reading
them through a header pointer resolves the three remaining scheduled words.
The twelve-byte layout is the same origin/dimension header already established
by the JP instructions and existing fixture. No padding, forced reload, special
compiler option or instruction edit is used. The complete source moves from
nonmatching into the exact build; all fog/background setup, cache reset, bounds,
sequence gates, resident release and packed/direct cell loading remain intact.

The existing checker now independently links the matching source. All thirty
complete initialization/cache cases pass retail, rebuilt and independent C,
including fresh/resident maps, background rotation exceptions, signed map and
coordinate edges, map-four spacing, special sequence gates, missing resources
and callback-time sequence/distance changes. Actual string/color/model/cache/
release/reset routines execute within the fixture's existing supplied file,
allocation and object-initialization boundaries. No new ordinary-play claim
is made. All thirteen images, 24 tool tests and 180-file Python checks pass.

Coverage is 472 matching C functions / 269,880 text bytes in 352 units, with
unchanged C data and six assembly functions. There are 38 nonmatching drafts
and four other provisional game entries. Inventory is 479 reviewed boundaries
of 520 provisional game entries, including the separately counted DebugMenu
draft, with 449 SDK candidates, no byte-range gaps and unchanged conflict and
unresolved-target counts.

Hurt's used comparison values, compound timer assignments and unsigned-delay
form do not resolve its two shifted-comparison words; no trial is adopted.
T1 MOTION.C's downed-state branch was checked read-only: its life-minus-maximum
threshold and non-strict comparison differ from T2 and do not justify replacing
T2's logic. Applying the header type alone to LoadStoryMap `80048e5c` also leaves
its draft at 4,792 bytes versus retail's 4,868, so that source is unchanged.
Continue these controller/loader boundaries and remaining game/engine recovery,
then all other images and whole-game validation. The complete goal stays active.

The mission map loader was committed as `e1c85f8` (Codex). Recovery now also
advances into `game/event.bin`, whose JP SHA-256 remains recorded in images.json.
The GAME.EXE module loader places it at `800d0610`, and RunEventSequence calls
`800d12cc`. Its prefix is data, not an entry stub. The complete text range is
`800d1150..800d6ee4` (23,956 bytes); it inherits GAME.EXE's `8008e464` GP and
contains no GP write. No module data/BSS ownership audit is claimed.

UpdateStoryPositionSpline `800d3f5c`/424 and UpdateStoryRotationSpline
`800d4104`/432 now match under the unchanged pinned compiler profile. The
StoryMotionKey and StorySplineControl types expose eight-byte keys, masked
13-bit times and the duration in the first tangent's pad halfword. Relative
position tangents use coordinate sums; rotation tangents use differences.
Zero denominators produce zero scales. Signed division, wrapped products,
narrowed output, interleaved stores and live key loads are preserved.

The existing owned-state/ABI fixture passes 1,754 cases on retail, rebuilt and
independently linked C, including every high flag combination, repeated and
reversed times, negative duration, extreme coordinates, product overflow and
overlapping keys/controls. Complete guarded buffers and returning ABI agree.
This is instruction evidence; story-motion capture replay and ordinary play
are not established by these helper checks.

The inventory tool now accepts a target and optional reference file while
retaining the previous GAME.EXE defaults. The event inventory has 39 provisional
entries, two reviewed boundaries, no byte gaps or extent conflicts, 86 external
call targets and 46 data-pointer targets without entries. All 86 call targets
are outside this module's text; these are not missing in-module functions.
The 46 data pointers still require review for internal labels. A headerless
overlay regression checks load mapping and separates external calls from data
pointers. GAME.EXE inventory is unchanged at 520 provisional/479 reviewed.

Total exact C recovery is 474 functions / 270,736 text bytes in 353 units:
472 / 269,880 in GAME.EXE and two / 856 in event.bin. C data and the six
assembly functions are unchanged; 38 main-image drafts and four other
provisional game entries remain. All thirteen images, 25 tool tests and
181-file Python checks pass. Continue event position/rotation interpolation
and existing story-motion captures alongside the main game/engine matching
boundaries, then the remaining images and whole-game validation. The complete
goal remains active.

The event tangent helpers were committed as `8d92d16` (Codex). Complete story
rotation interpolation `800d38d0`/792 and relative-position interpolation
`800d3be8`/884 now also match. Rotation keeps the frame delta in each coordinate
expression; position decodes the signed flags with `(flags >> 14) & 3`. These
ordinary source forms resolve the remaining register/shift differences under
the unchanged compiler profile. The tangent signatures now record the second
option argument forwarded from interpolation; the tangent bodies do not read
it, and their emitted bytes are unchanged.

Both bodies preserve cached interval traversal, thirteen-bit time masks, the
linear flag, the strict span-below-64 spline gate and zero-span handling.
Position temporarily saves and clears the first key's coordinates before the
shared GTE spline evaluation, restores all eight bytes and scales the result.
Rotation clamps an overrun frame; position returns -1 without changing output.
The final segment-end test can override rotation's initial -1 result with 1.
Unchecked key scanning and sequential loads/stores are preserved.

The story fixture now reuses the existing MotionMachine GTE hook and pose
publication boundary alongside ThinkingMachine's ABI checks. It passes 4,320
interpolation steps/cases, including carried forward/backward jumps, zero
spans, the 63/64 threshold, all high flag combinations, short frame narrowing,
end overruns and outputs overlapping keys or controls. All 1,754 tangent cases
still pass. Expected temporary key state, ordered helper/evaluation calls,
complete guarded memory, results and returning ABI agree on retail, rebuilt
and independently linked C.

The existing `jp-story-motion-oracle.jsonl` replay passes all 6,009 states in
429 animation cases across 145 events. It reads each EVT from the user's JP
volume/CAB, verifies the module identity and executes the retail actor-motion
caller `800d3554` with all four recovered functions substituted on the third
machine. Saved positions/joint rotations, full clip/record/model buffers,
guards, interpolation calls and pose submissions agree. Matrix publication
is supplied exactly as in the existing capture producer; this is instruction
motion evidence, not rendered-scene or ordinary-play validation.

Standalone fixture compilation now accepts a target so event code resolves
its own helper addresses and inherited main-image symbols. The existing
main-image placement checker also retains its 306 route/407 label cases with
the unchanged default fixture target. All thirteen image checks, 25 tool tests
and 181-file Python checks pass.

Exact C coverage is 476 functions / 272,412 text bytes in 355 units: GAME.EXE
remains 472 / 269,880 in 352 units; event.bin is four / 2,532 in three units.
All C data and six assembly functions are unchanged. The event inventory has
four reviewed boundaries out of 39 provisional entries, with unchanged
external-call/data-pointer counts and no gaps/conflicts. Main-image inventory
and its 38 drafts/four other provisional entries are unchanged. Next recover
the event motion callers/control initialization, then event loading/dispatch,
while continuing main game/engine matching and the remaining images. The
complete goal remains active.

Story interpolation was committed as `bda73ec` (Codex). The complete actor
motion updater `800d3554`/384, retained-position actor updater `800d36d4`/192
and sprite hold path `800d38c8`/8 now match. The event actor dispatcher at
`800d2e6c` chooses the model/sprite pair using the record's signed sprite flag
and its playback-running gate. The sprite hold entry is an actual no-op.
The update caller consumes a full-word frame argument and narrows it at the
interpolator calls. Reusing its root result as the later joint index and
expressing the complete/incomplete root branches directly reproduce the
original register allocation without special flags or instruction edits.

StoryMotion exposes the reviewed 488-byte record: previous four-word vector,
three-word position, twenty-one spline controls, model/sprite pointer, five
attachments, animation header pointer, an unclassified word, model identity,
shadow size and sprite flag. StoryAnimation begins at animation-block + 16;
its track pointers and signed part count use the already verified EVT layout.
The two unknown words remain explicitly unclassified. This does not recover the
module's global data ownership or full loader.

The complete sprite-motion draft at `800d3794`/308 also preserves root-delta
accumulation and converts the first rotation track's Y component into three
RGB bytes. It is the correct size/frame and differs only in three prologue
instructions at `800d37a8..800d37b0`. Natural declaration, pointer, result and
branch forms were checked; no trial forces the missing schedule. It remains
outside the exact build, with its reviewed boundary tracked separately.

The story checker adds 860 caller cases on retail, rebuilt and independently
linked C. They cover signed/zero/twenty-part counts, wrapped position sums,
root completion/overrun resets, frame narrowing, held paths, pointer/count
changes during pose publication, and overlapping actor/model/sprite storage.
The sprite's first RGB store can change its own pointer; later channels reload
that pointer. The model's parts pointer is cached before interpolation while
the animation pointer/count are reloaded per joint. Copying a live root delta
also preserves the original untouched stack pad word; other resets clear only
the three previous-position components.

All 6,009 saved JP motion states now pass with the complete recovered actor
caller and four interpolator/tangent functions independently linked together.
All 1,754 tangent and 4,320 interpolation cases still pass. Full guarded buffers,
ordered calls, pose submissions and returning ABI agree. Matrix publication
remains a supplied boundary; rendered scenes and ordinary play remain open.
All thirteen image comparisons, 25 tool tests and 181-file Python checks pass.

Exact C coverage is 479 functions / 272,996 text bytes in 357 units: GAME.EXE
remains 472 / 269,880 in 352 units; event.bin is seven / 3,116 in five units.
Event inventory is eight reviewed boundaries of 39 provisional entries,
including the one nonmatching sprite draft; all other inventory counts and
C data/assembly coverage are unchanged. There are 38 main-image drafts plus
this event draft, with the same four other provisional main-game entries.
Continue event camera motion `800d2c7c`, control reset `800d29f0`, the sprite
schedule and event loader/dispatcher, alongside main game/engine matching and
the other images. The complete goal remains active.

Story actor/sprite callers were committed as `dec7a06` (Codex). The complete
camera updater `800d2c7c`/496 and retained motion reset `800d29f0`/652 now match.
Camera root completion clears previous XYZ, but root overrun retains it;
angle clamping independently gates the SDK direction calculation. Reference
view submission remains unconditional. The reset restores -90 preroll,
expression/effect cursors, thirty-two packed facial states and camera/actor
spline controls, preserving live counts/pointers. No incoming call, pointer
or branch to the retained reset is identified; do not claim a restart feature.

The new global accesses exposed an image-level addressing boundary. Event text
has no GP references. Giving this image the explicit `small_data_limit: 0`
profile matches both complete functions and leaves all seven earlier event C
functions unchanged. Builds, matching and standalone fixture linking use the
same setting; other images retain the original default. The inherited GP for
main-image calls remains unchanged. Ordinary control advancement and separate
camera/actor animation locals resolve the remaining allocation differences.
No per-function flag adjustment or compiler-only source scaffolding is used.

The reviewed EVT header now includes picture identifiers and resource/command/
track offsets, keeping +68 unclassified. Animation block prefixes and packed
facial states are typed. Full module data ownership and loader recovery remain
open. PopMatrix accepts the observed unused argument in the camera caller;
RotTrans still stores its flags word through the null pointer supplied by the
game. The bounded GTE fixture records this store without claiming complete
hardware flag emulation.

The new camera fixture passes 816 carried/owned steps with real SDK matrix
construction, save/restore and transform calls. It reuses the existing story
and camera GTE models, comparing full guarded memory, SDK/interpolation calls,
shared GTE state, matrix bytes and returning ABI across retail, rebuilt and
independently linked C. Final view submission is supplied. The reset fixture
passes 300 cases with real tangent helpers, including full actor/joint capacity,
negative/zero counts and live pointer/count/flag changes. These are instruction
checks, not rendered playback or ordinary-play evidence.

All thirteen image comparisons, 27 tool tests and 183-file Python checks pass.
The standalone matcher also reproduces both new spans exactly. The event
profile retains all 1,754 tangent, 4,320 interpolation and 860 motion-caller
cases and all 6,009 saved JP motion states across 429 animation cases/145 events.
Matrix publication remains supplied in that existing actor-motion replay.

Exact C coverage is 481 functions / 274,144 text bytes in 359 units: GAME.EXE
remains 472 / 269,880 in 352 units; event.bin is nine / 4,264 in seven units.
Event inventory is ten reviewed boundaries of 39 provisional entries,
including the unchanged sprite draft, with no gaps or extent conflicts.
Its 86 external/unresolved call targets and 46 data-pointer targets remain
unchanged. Main-image inventory, 38 main drafts/four other provisional entries,
C data and six assembly functions are unchanged. Continue the active event
loader/actor dispatcher, sprite schedule and remaining main game/engine drafts,
then the remaining images. Full module playback, ordinary-play validation and
the complete decompilation goal remain open.

Event camera/reset and the verified image addressing profile were committed
as `2ef4e07` (Codex). The active actor dispatcher `800d2e6c`/1,768 now matches
in full. It caches actor count once, selects model/sprite update/hold from live
playback state, and independently gates visual submission. Resource 286 copies
the flame template; 287 cycles RGB; 288 clamps its phase-dependent color change.
Other sprite identities retain the same-point world-line call. Shadows preserve
the two foot layouts, both terrain queries, missing-height gate and live width;
five attachments are subsequently visited with live slot/storage reloads.

The matched source retains signed short counters and the original evaluation
order. Held-first conditions, a direct identity chain, per-branch sprite calls
and reuse of the phase/color short as the later slot index reproduce the code
without special flags or artificial state. The sprite updater `800d3794`/308
also now matches: explicitly advancing its control pointer after the root phase
resolves the last three scheduling differences. Its complete source is promoted
from nonmatching, and both motion fixtures now use that exact source.

The dispatcher checker passes 370 owned cases and 96 real-motion integrations
on retail, rebuilt and independently linked C. Its cases include full/empty
counts, draw/hold policy, all sprite phases and clamp edges, aliases/overlapping
copies, both shadow layouts, missing terrain and live pointer/header/width/slot
changes at supplied boundaries. The real clamp executes; integration also runs
all motion/interpolation/tangent bodies. Complete guarded memory, call order,
pose submissions and returning ABI agree. Drawing/world/terrain and model-matrix
publication remain supplied, so no rendered playback or ordinary-play claim is
made. Existing 1,754 tangent, 4,320 interpolation, 860 motion-caller cases and all
6,009 JP motion states remain passing.

All thirteen image checks, 27 tool tests and 184-file Python checks pass. Exact
C coverage is 483 functions / 276,220 text bytes in 361 units: GAME.EXE remains
472 / 269,880 in 352 units; event.bin is eleven / 6,340 in nine units. The eleven
reviewed event boundaries now all match, spanning `800d29f0..800d42b4` contiguously.
The module still has 39 provisional entries, no gaps/conflicts and unchanged
86 external/unresolved call and 46 data-pointer targets. There are no event C
drafts left; the 38 main-image drafts and four other provisional main entries
are unchanged, as are C data and six assembly functions.

Continue the event loader `800d1c78`/3,448 and scene setup/entry dispatch, then
its remaining effect/dialogue/resource paths, alongside remaining main game/
engine matching and the other images. The module's complete data ownership,
full playback and ordinary-play evidence remain open. The complete goal is
still active.

Actor dispatch and exact sprite motion were committed as `3b8b25e` (Codex).
The complete story resource loader `800d1c78`/3,448, scene setup
`800d1150`/288 and event/map lookup `800d6e94`/80 now match. They connect
motion control initialization to texture/CAB/EVT loading, costume selection,
shared character/prop/sprite caches, optional facial archives, model part-count
clamping, separate clothing instances, weapon attachments and portrait/picture
loading. The source preserves the unused loader argument, live CurrentResource
paths, signed counts, unchecked allocation/search behavior and exact scene
phase/pointer-clearing order.

The EVT header now types its XA descriptor and map-region offset. Its eight
picture slots overlap the caption offset at +60; the explicit union retains
both access patterns. Five offset locals preserve the retail metadata snapshot
before audio publication. Separate camera storage, raw identity handling and
ordinary switch/branch order resolve the compiler schedule under the established
event image profile. No artificial locals, register pins or flag exceptions
were introduced. New descriptive resource bindings preserve unclassified data
where its ownership is still unknown.

The new loading fixture passes 334 owned resource cases and 36 scene/map cases
on retail, rebuilt and separately linked C. It covers shared-cache reuse,
costumes, null sprite identities, uncached clothing, signed/zero/full counts,
twenty joints, animation/model count differences, facial presence/return widths,
weapon order, all eight picture entries, map truncation and live state changes
at resource/tangent boundaries. Full guarded buffers, ordered calls and returning
ABI agree. Real sprintf, memory clearing, pointer-bundle relocation and both
tangent helpers execute. File/texture/model acquisition, model linking/dimensions,
camera view submission and GPU upload remain supplied boundaries.

The same checker uses the existing capture's 145 event identities and the user's
verified JP CAB/EVT data. All 145 complete scripts pass loader initialization,
including the 335,048-byte largest script. This is not a new playback capture
or ordinary-play result. The separate existing 6,009 saved motion states still
pass across 429 animation cases/145 events, as do 1,754 tangent, 4,320
interpolation and 860 motion-caller cases.

Exact C coverage is 486 functions / 280,036 text bytes in 364 units: GAME.EXE
remains 472 / 269,880 in 352 units; event.bin is fourteen / 10,156 in twelve
units. The module now has fourteen reviewed/exact boundaries of 39 provisional
entries, with no gaps or extent conflicts and unchanged 86 external/unresolved
call targets and 46 data-pointer targets. The contiguous exact C span now runs
from `800d1c78` through the instruction before `800d42b4` (9,788 bytes), plus the
separate scene and lookup bodies. Main inventory, 38 main drafts/four other
provisional entries, C data and six assembly functions remain unchanged.
All thirteen image comparisons, 27 tool tests and 185-file Python checks pass.

Continue the active event loop `800d12cc`/2,476, teardown `800d1270`/92,
resource helper bodies (`800d5840`, `800d5ad4`, `800d5e80`, `800d6178`,
`800d63a8`, `800d63e4`, `800d6570`) and effect/dialogue paths. Keep the
remaining main game/engine drafts and other eleven images on the active plan.
Full event playback, module global/data ownership and ordinary-play validation
remain open. The complete goal remains active.

Story resource loading/setup was committed as `4469500` (Codex). The complete
active event entry RunEventModule (`800d12cc`/2,476) and FreeStoryScene
(`800d1270`/92) now match. The loop preserves input edge detection, signed reset
hold timing, separate single-scene/consecutive-story skips, XA readiness and
sector-offset catch-up, picture fading/countdown, ordered motion/effect/map/
collision calls, letterboxing and campaign-kind-dependent exits. Both retail
scratchpad-stack sections use the existing reviewed macros (48 instruction
bytes total); calls outside those sections return to the normal stack.

Picture arithmetic retains its byte/halfword views and shift order. SDK setXY4
preserves primitive component assignment order. The four framebuffer-row clears
share a scoped macro using the real allocation, rectangle and counter locals;
there are no artificial locals, register pins, flag exceptions or patched
instructions. Cleanup restores projection and sound, frees the map, clears map
and shared effects with live map rereads, then clears LastAllocation. The local
pause flag has no identified nonzero writer; its retained branch is not claimed
as an active pause feature.

`check_story_playback.py` passes 778 owned schedules and ten direct cleanup
cases on retail, rebuilt and independently linked C. They cover signed/zero/
negative frames and counts, XA return-width/readiness/catch-up cases, both skip
paths, held buttons/disconnection/reset wrap edges, all exit categories, picture
fade arithmetic, late callback mutations, ordered external calls, immutable
fields/guards, stack restoration and returning ABI. Supplied callees clobber
caller-saved registers. The fixture uses the existing owned instruction machine;
scene/motion/render/audio/input/resource boundaries are supplied. Its retained
pause-branch case explicitly injects the otherwise unwritten local flag.

The same checker optionally reuses `jp-story-exit-oracle.jsonl` and its original
recorder contract from the PC research. All 48 traces / 576 presented states
pass with the original presentation body executing alongside retail/rebuilt/
independent loop C. Fade mode/duration/age, frame, exit age, blend intensity and
letterbox displacement agree. Separate machine instances preserve each boundary
configuration; no translated-code mutation is needed during a case. This is
existing bounded exit evidence, not a new ordinary-play recording.

Exact C coverage is now 488 functions / 282,604 text bytes in 366 units:
GAME.EXE remains 472 / 269,880 in 352 units; event.bin is sixteen / 12,724 in
fourteen units. Scene setup, cleanup, active playback, loading and motion now
form the contiguous exact C span `800d1150..800d42b4` (12,644 bytes), plus the
80-byte map lookup. The event inventory has 39 provisional / sixteen reviewed
entries, zero gaps/conflicts and unchanged 86 external/unresolved call and
46 data-pointer targets. Main drafts/other provisional entries, C data and
six handwritten assembly functions are unchanged.
All thirteen image comparisons, 27 tool tests and 186-file Python checks pass.

Next: recover UpdateStoryCommands (`800d42b4`/2,412), presentation
(`800d4c20`/1,684 and `800d52b4`/272), faces and the remaining resource/dialogue
helpers, reusing the existing saved effect/overlay/face records. Keep the remaining
main game/engine drafts and other eleven images on the active plan. Full event
resource-helper/data ownership and ordinary-play validation
remain open; the complete goal is still active.

Story playback/cleanup was committed as `2d3a271` (Codex). Complete presentation
`800d4c20`/1,684 and skipped-draw stepping `800d52b4`/272 now match, together
with their two 24-byte switch tables. They preserve signed fade postincrement
and clamp/clear rules, ordered tint/warp submission, all seven portrait ages and
DMA packets, live color reads, and drawn-only caption countdown/submissions.
Ordinary array indexing and explicit byte comparison views resolve the code
generation under the established image flags.

The complete command dispatcher `800d42b4`/2,412 now has a behavior-checked draft
under `nonmatching/game/event.bin/`. Its entire effect switch and all expression
operations match; six instructions forming the face-state/archive table addresses
at `800d4a8c..800d4aa4` still differ. The 152-byte switch table is exact, but neither
draft text nor data increases exact coverage. Preserve its exact-frame effects
versus through-frame+1 expressions, live cursors/archives/held channels, signed
color packing, in-place pool height change and the radial burst's zero final
direction. No register pins, patched instructions or flag exceptions were added.

`check_story_commands.py` passes 436 owned command cases and 494 draw/step cases
on retail, rebuilt and independently linked C. Whole guarded buffers, separately
checked immutable fields, ordered helper arguments and returning ABI agree.
The same checker reuses six saved JP overlay traces / 15,508 updates and seven
facial traces / 8,847 updates with the user's verified EVT data. The original
facial-animation body executes for the latter; facial texture/flame helpers and
effect/render submissions remain supplied. This is bounded evidence, not full
event rendering or ordinary play.

Exact C coverage is 490 functions / 284,560 text bytes in 368 units: GAME.EXE
remains 472 / 269,880 in 352 units; event.bin is eighteen / 14,680 in sixteen
units, plus 48 C-generated switch-table bytes. The event inventory has 39
provisional / nineteen reviewed entries, eighteen exact, zero gaps/conflicts,
86 external/unresolved call targets and 46 data-pointer targets. Its prior
contiguous exact span `800d1150..800d42b4` is unchanged; presentation adds
`800d4c20..800d53c4`. The 38 main drafts, four other provisional main entries,
main C data and six handwritten assembly functions are unchanged.

All thirteen image comparisons, 27 tool tests and 187-file Python formatting/
lint checks pass. The command/presentation fixture and both saved record sets
pass against the rebuilt image and separately linked C.

Next: finish the command address-setup match, recover facial animation
`800d53c4`, texture/actor-flame helpers, captions and remaining resource helpers.
Continue remaining main game/engine drafts and the other eleven images. Full
event resource/data ownership and ordinary-play validation remain open. The
complete goal is still active.

Presentation and the verified command draft were committed as `c15ca16` (Codex).
Complete facial animation `800d53c4`/748, face-image decoding `800d56b0`/168,
face upload `800d5758`/232, actor flames `800d66bc`/300 and palette preparation
`800d67e8`/288 now match. The first three extend the exact presentation span to
`800d4c20..800d5840`; the last two form `800d66bc..800d6908`. The palette helper
repeats the recovered GAME.EXE item-image algorithm with separate module state.

Facial cycles retain all 32 slots, cached animation versus live held/archive/
model fields, signed upload-count gating of only the first channel's random
start, unconditional age advancement after a suppressed upload, and second-
channel random/restart rules. The decoder retains untouched mode/palette geometry,
signed palette-length shifts and halfword region offsets. Upload lookup scans
six model slots backward and increments the counter even on failure. Actor flames
use the real effect allocator and reread the model and signed joint count after
each construction. No source-only register pins, artificial state or flag
exceptions were introduced.

`check_story_faces.py` passes 1,721 owned facial cases, 512 image/palette cases,
144 integrated facial ticks and 25 flame cases across retail, rebuilt and
independent C. Whole expected buffers, guards, call order and returning ABI agree.
RNG, SDK TIM parsing and effect allocation/registration/eviction/memset execute
directly; only the final GPU transfer is supplied in facial integration. Other
cases explicitly supply texture calls to test callback mutations. The existing
command checker now independently links the facial body: all 8,847 saved JP
facial updates, 15,508 overlay updates and 930 owned command/presentation cases
remain passing. These are bounded instruction checks, not ordinary play.

Exact C coverage is 495 functions / 286,296 text bytes in 373 units: GAME.EXE
remains 472 / 269,880 in 352 units; event.bin is 23 / 16,416 in 21 units, plus
48 switch-table bytes. The event inventory has 39 provisional / 24 reviewed
entries, 23 exact, zero gaps/conflicts and unchanged 86 external/unresolved call
and 46 data-pointer targets. The six-instruction command draft, 38 main drafts,
four other provisional main entries, main C data and six handwritten assembly
functions are unchanged.

All thirteen image comparisons, 27 tool tests and 188-file Python formatting/
lint checks pass. The focused face/image/flame checks include absent archives
and inactive nonzero channel bytes; their full expected buffers remain unchanged
where required.

Next: finish the command address-setup match, recover caption preparation/drawing
and the texture/character/object/sprite/clothing/portrait resource helpers.
Continue remaining main game/engine drafts and the other eleven images. Module
data ownership, full scene integration and ordinary-play validation remain open;
the complete goal is still active.

Facial animation, image helpers and actor flames were committed as `b2fc028`
(Codex). The next increment recovers six caption functions (756 text bytes):
PrepareStoryCaption `800d6908/124`, PackStoryCaption `800d6984/124`,
FindStoryGlyph `800d6c98/72`, UploadStoryGlyph `800d6ce0/152`,
ExpandStoryGlyph `800d6d78/96` and GetStoryGlyphPosition `800d6dd8/188`.
The separate 664-byte DrawStoryCaption draft reproduces behavior but retains
29 instruction differences in coordinate/texture-page register allocation and
scheduling. It stays outside exact source coverage. Natural scalar code and
existing SDK macros are used, with no flag exceptions or compiler scaffolding.

The caption fixture passes 308 glyph cases, 450 placement cases, seven division
traps, 388 packet cases, 274 packing/upload cases and six carried prepare/draw
cycles across retail, rebuilt and independently linked C. Tests cover duplicate
and sentinel glyphs, every byte pattern, overlapping conversion, signed division,
count/coordinate wrap, aliased output stores, two-byte control terminators,
font/custom threshold, empty and long captions, page switching, call-time changes,
packet padding and DMA aliases. Only font lookup, sync and GPU uploads are supplied;
actual work-buffer getter/setter executes. These are instruction cases, not
ordinary play or rendered text.

Exact C coverage is now 501 functions / 287,052 text bytes in 379 units:
GAME.EXE remains 472 / 269,880 in 352 units; event.bin is 29 / 17,172 in
27 units plus 48 switch-table bytes. All thirteen images remain byte-identical.
The event inventory is 39 provisional / 31 reviewed entries, 29 exact and two
verified drafts, with no gaps/conflicts; the 86 external/unresolved call and
46 data-pointer targets are unchanged. Main drafts and assembly counts are
unchanged. All 27 tool tests and 189-file Python formatting/lint checks pass.

Next: recover the eight remaining event resource helpers at `800d5840..800d66bc`
(texture archive wrapper/body, character, object, sprite, clothing and portrait
paths), then resolve command/caption matches. Continue remaining main game/engine
work and all other eleven images. Module data ownership, full scene integration
and ordinary-play validation remain open. The complete goal remains active.

Caption preparation/glyph helpers and the caption drawing draft were committed
as `5fb60aa` (Codex). All eight remaining event resource bodies at
`800d5840..800d66bc` now have readable C. Five match exactly: archive loading
`800d5840/52`, sprite loading `800d6178/560`, clothing model loading
`800d63a8/60`, clothing texture assignment `800d63e4/396` and portrait loading
`800d6570/332`. These add 1,400 exact text bytes under the unchanged image flags.

The three new complete drafts remain in `nonmatching/game/event.bin/`.
UploadStoryTextureArchive compiles to 608 bytes with four global-base register
instruction differences. LoadStoryObject compiles to 760 bytes with seven
instructions differing only in the model/asset register choices. Reusing the
image/face loop index retains retail's loop-counter allocation. LoadStoryCharacter
compiles to 928 versus 940 bytes, with rectangle-pointer allocation and scheduling
still different. No compiler-only locals, register pins or exceptional flags were
introduced. The command/caption drafts retain their six/29 instruction differences.

The texture-region layout is now named for its pixel and palette origins. The
clothing default slot six intentionally overlaps sprite-origin data; its texture
page Y still comes from the live character slot. Character/object loaders retain
reads through their just-freed temporary instances. Character -1 uploads original
coordinates without consuming a texture slot; modes below -1 remap textures and
patch the retained header. Object mode zero preincrements its sprite slot before
patching. Palette coordinates use signed 16-bit intermediate arithmetic, and
sprite versus portrait free/sync/template order remains different.

`check_story_resources.py` passes 220 nested archive cases, 288 character/object
cases, 73 sprite/portrait/clothing-file cases, 108 clothing texture cases and
30 callback/boundary cases across retail, rebuilt and independently linked C.
A further twelve-call carried sequence preserves model relocation, repeated face
patches, slot consumption and heap state. Formatter, pointer relocation, palette
preparation, TIM parser, model creation/free, allocator and sprite setup execute;
only file acquisition and GPU upload/sync are supplied. Complete guarded buffers,
returns, returning ABI, helper order and uploaded data agree. These checks do not
establish disc transport, rendered scenes or ordinary play.

Exact C coverage is 506 functions / 288,452 text bytes in 384 units: GAME.EXE
remains 472 / 269,880 in 352 units; event.bin is 34 / 18,572 in 32 units,
plus 48 switch-table bytes. Its entire identified `800d1150..800d6ee4` text
span has reviewed C bodies, with 5,384 bytes in five nonmatching drafts. The event
inventory reports 39 provisional / 39 reviewed entries, no gaps or conflicting
extents, and unchanged 86 external/unresolved call and 46 data-pointer targets.
Main drafts, C data and six handwritten assembly functions are unchanged.
All thirteen exact image comparisons, 27 tool tests and 190-file Python checks
pass, together with the focused resource fixture against the updated build.

Next: resolve the five event matches and recover source-owned module data while
continuing the remaining main game/engine work. Extend the existing story loader
checks through these resource bodies using the user's assets; current owned
resource checks do not yet establish complete scene integration. The other eleven
images, ordinary-play comparison and the full-game boundary audit remain open.
The complete goal remains active.

Story resources were committed as `69a6244` (Codex). Returning to the main
mission/engine path, complete LoadActorResources `8001bed4..8001c4c8` now
matches all 1,524 bytes. Indexed face and alias-definition traversal, plus one
selector reused across character lookup, face traversal and texture lookup,
reproduce the original register allocation and 168-byte frame. The previous
160-byte frame difference disappears without padding or exceptional flags.
The readable source moves into `src/game.exe/actor_resources.c` and the exact
build; no gameplay policy or resource lifetime changes are introduced.

The existing 120-case checker now independently links the exact source. Retail,
rebuilt and independent C agree on cache aliases, duplicate/cached actors, map-12
model replacement, fixed versus six-slot textures, slot exhaustion, signed CLUT
arithmetic, all TIM pixel modes, retained palette descriptors, upload/deferred
sync order and empty-cast dangling pack behavior. Real allocator, model, pack,
string and TIM routines execute; file transport/existence and GPU submissions
remain supplied boundaries. This does not establish ordinary-play evidence.

Exact C coverage is 507 functions / 289,976 text bytes in 385 units. GAME.EXE
is 473 / 271,404 in 353 units; event.bin remains 34 / 18,572 in 32 units.
C data and six reviewed handwritten functions are unchanged. Main inventory is
520 provisional / 480 reviewed boundaries, including the separately counted
DebugMenu draft. Thirty-seven main-image drafts and four other provisional
engine entries remain. The one SystemOut extent conflict, 36 unresolved call
targets and 329 data-pointer targets are unchanged. All thirteen image comparisons,
27 tool tests and 190-file Python checks pass.

Continue the main actor/controller and mission-loader matches, and the game data
module's mission equipment path (`InitMissionEquipment` at `800d0c60`, selection
at `800d0c90`, updates at `800d1fa8`). The module also owns the actor definitions
and cast tables used by the newly matching resource loader. Existing PC equipment
records and module analysis are available for reuse. Five event drafts, source
data ownership, other images and ordinary-play comparison remain open. The
full-game goal remains active.


Mission actor resource matching was committed as `70cefe5` (Codex). The next
increment starts the game data module, loaded at `800d0610` by the mission loop.
Its contiguous `800d0c60..800d2f68` code span contains seven provisional functions
and 8,968 text bytes. Data precedes and follows that span. The module inherits
main GP `8008e464`, but its code uses absolute global accesses and no GP-based
accesses; its image profile therefore uses `-G0`, as for the event module.
The old analysis split at `800d12cc` is an internal equipment-selector
continuation, not a new function, and the prefix-data pseudo-functions are
excluded from the inventory.

Four complete functions match exactly under that image profile:
InitMissionEquipment `800d0c60/48`, DrawEquipmentDescription `800d1f20/136`,
UpdateMissionScenario `800d1fa8/132` and SpawnMissionArrow `800d2d34/564`.
The former UpdateMissionEquipment name was misleading: this callback runs
training for map zero and arrow attacks for maps 6, 21 and 23. The main mission
call sites now use the corrected descriptive name. The drawing helper positions
a retained 40-byte textured description quad; it is not a selection-bar helper.

The arrow body preserves the signed update flag, 300-tick gate, live difficulty
read after the first RNG call, division-by-zero trap, cached starting X/Z, live
player-height reads and state-five height special case. Its fourth random value
remains in the source vector's padding, while direction padding is -1. Arithmetic
wrap and operation order remain those of the retail MIPS body. A single height
assignment and ordinary vector assignments reproduce the 56-byte frame and all
instructions without padding, register pins or per-function flags.

`check_mission_scenario.py` compares retail, rebuilt and independently linked C
with the existing CPU/returning-ABI fixture. Four file cases, 78 signed map/update
cases, 168 whole-quad cases, 1,260 tick/RNG/difficulty/position cases, three division
traps and eight live callback mutations pass. A carried 2,403-tick scenario agrees
on five arrow submissions and retained RNG. Actual RNG and SDK sine/cosine run;
file acquisition, training, arrow construction and polygon submission are supplied
boundaries. These are bounded behavior checks, not full training, equipment,
rendering or ordinary-play evidence.

Coverage is 511 exact C functions / 290,856 text bytes in 389 units: GAME.EXE
473 / 271,404 in 353 units; event.bin 34 / 18,572 in 32 units; game/datamng.bin
4 / 880 in four units. Main and event drafts, C-generated data and six handwritten
assembly functions are unchanged. The data-module inventory reports seven
provisional / four reviewed boundaries, no gaps or conflicting extents, 38 external
call targets and 17 data-pointer targets without entries. Its three unrecovered
functions occupy 8,088 bytes: equipment selection (3,732), description texture
construction (1,020) and training (3,336).
All thirteen image comparisons, 27 tool tests and 191-file Python formatting/lint
checks pass, as does the focused scenario checker against the updated exact build.

Continue those mission paths and remaining main game/engine matches. The five
event drafts, source-owned module data, ten other images, full boundary audit
and ordinary-play comparison remain open. The complete goal remains active.


The first game data-module recovery was committed as `e86bafe` (Codex).
PrepareEquipmentDescription `800d1b24/1,020` now also matches completely. It
reuses the verified T1 SetupTelop rasterizer with T2's VRAM strip at X=0,
Y=480 minus line times 16, texture V=224 minus line times 16, and no custom-star
substitution. The original unsigned-long Krom2RawAdd argument declaration matters:
it reproduces the last differing OR instruction without a source-order workaround.
All loops, corner shades, missing-font behavior and the 560-byte frame match
under the established data-module profile.

The independent CPU checker supplies synthetic font bitmaps and compares every
uploaded 16x15 image, rectangle and retained primitive. Retail, rebuilt and
independently linked C pass 360 text/glyph/signed-line cases, 27 missing/alternate
font cases, eight live callbacks, two aliased input cases and six carried
prepare/draw cycles with four submissions. The actual memset and texture-page
SDK helper execute. Cases preserve the two-high-byte gate, sixteen-glyph limit,
skipped missing glyphs, all-missing width underflow, byte/short coordinate wraps,
font updates and text changes at callbacks. The row shading expectation uses an
independent neighborhood calculation rather than the source's four-case walk.
Font acquisition and GPU calls remain supplied boundaries; no BIOS contents,
rendered pixels, complete equipment selection or ordinary play are established.

Exact C coverage is now 512 functions / 291,876 text bytes in 390 units.
The main image and event module are unchanged; game/datamng.bin has five exact
functions / 1,900 text bytes in five units. Its inventory has seven provisional /
five reviewed entries, no gaps or conflicting extents; 38 external call and 17
data-pointer targets without entries remain. Equipment selection (3,732 bytes)
and training (3,336 bytes) are the two remaining identified module bodies.
All thirteen image comparisons, 27 tool tests and 192-file Python formatting/lint
checks pass, together with the focused preparation/drawing checker on the exact build.
Continue those mission/game paths, remaining main and event matches, source data
ownership, ten other images and full-game evidence. The goal remains active.


Equipment description rasterization was committed as `19b0f45` (Codex).
The complete SelectMissionEquipment `800d0c90/3,732` now has a readable draft.
Its six-slot stock/loadout flow, navigation, command history, resources,
presentation, confirm/cancel and cleanup preserve the retail order. This includes
the unsigned map gate, initially uninitialized buttons/history, initial unpaid
grapple, per-item cap loop behavior, retained capacity-error sound, live character
reads, wrapped stock refund and item-19 equipment flag.

All but one instruction match, including frame size, local addresses and register
allocation; the 52-byte switch table is exact. The remaining highlight-color load
uses 240 rather than -16 before a byte store and unsigned reload. Do not change
shared SDK types, pin registers or add compiler scaffolding to hide this difference.
The draft remains outside exact C coverage. Ordinary locals, chained sprite
dimensions and reuse of the existing index reproduce the original layout.

The existing JP equipment records pass all 88 traces / 26,100 updates on retail,
rebuilt and independently linked C. The checker compares every recorded state,
final result, supplied helper call, sprite/background packet and complete guarded
buffer. It also passes 24 character/map/confirm/cancel cases, eight inherited
button/history cases, sixteen sprite/flag/rotation cases and five live callback
mutations. Actual bundle relocation/free dispatch and memset execute; acquisition,
rendering, audio, controller reads and frame presentation are supplied boundaries.
This does not establish ordinary play or rendered pixels.

Exact C totals remain 512 functions / 291,876 text bytes in 390 units. The data
module has seven provisional / six reviewed bodies, no gaps or extent conflicts,
38 external call targets and 17 data-pointer targets without entries. Its five
exact bodies occupy 1,900 bytes; the selector's 3,732 bytes remain nonmatching.
UpdateMissionTraining `800d202c/3,336` is its only unrecovered identified body.
All thirteen full-image comparisons, 27 tool regression tests and 193-file Python
formatting/lint checks pass. The focused selector checks above also pass against
the exact rebuilt images and independently linked draft.
Continue there, then remaining main engine/event matches, source data ownership,
ten other images, complete-boundary review and full-game evidence.


Complete equipment selection was committed as `40ea3fb` (Codex).
UpdateMissionTraining `800d202c/3,336` now matches exactly, including all forty
switch-table bytes and the 64-byte frame. The complete body loads training
resources, selects one of four courses, interprets all ten lesson commands,
updates narration/captions, replenishes shuriken, resets practice guards and
animates/draws the five-phase target marker. The 27 lesson rows and other module
data still come from the verified disc; their typed layouts and bindings are
reviewed separately from C-owned data.

Source keeps signed-short tile coordinates after division, strict-radius entry,
inclusive course bounds, first-loop two-thirds action gates, wrapped repetition
counts, camera transition rules, grapple-before-shuriken selection, narration
completion and current-versus-next target behavior. Captions update before lesson
advancement; the following marker visibility reads the advanced lesson. The motion
pointer and marker translation are cached at their original points, while helper
callbacks can change the current player, lesson and presentation data. Marker
angles wrap as shorts; each face vertex selects a brightness through its signed
byte offset. Drawing leaves ModelDrawMode at six.

The complete controller passes 886 retail/rebuilt/independently-linked-C cases:
36 resource-initialization cases, 24 course-entry/replenishment/guard-reset/boundary
cases, 450 action/timing/repetition cases, 167 camera/wall/item/audio cases,
141 reach/guard-defeat/shuriken cases, sixty caption/pulse/marker cases and eight
live helper mutations. Every helper sequence, relevant packet, guarded buffer and
returning ABI agrees. Actual RNG and sine execute. File/model/sprite acquisition,
actor/item helpers, narration and model transformation/drawing are supplied leaves;
these checks do not establish rendered output or ordinary play.

The module now has all seven provisional boundaries reviewed, six exact C bodies
and one complete selector draft. There are no inventory gaps or extent conflicts;
38 external call and 17 data-pointer targets without entries remain. Exact C totals
are 513 functions / 295,212 text bytes in 391 units. Main and event recovery totals
are unchanged; game/datamng.bin contributes 5,236 text and forty switch-table bytes.
All thirteen image comparisons, 27 tool tests and 194-file Python formatting/lint
checks pass. The focused training and existing mission-scenario checks also pass
with the exact rebuilt module and independently linked C.
Continue remaining main game/engine and event matches, module data ownership,
the other ten images, full boundary review and ordinary-play evidence. The full
goal remains active.


Retained-helper review after training commit `a7b3fd3` resolves the four remaining
main-image entries that had no source bodies. The three return-only routines at
`80034838`, `80053534` and `800583ec`, plus the 20-byte actor health copy at
`8005a208`, now match as C. ItemHandlers[28] identifies the middle empty routine
as ControlNoopItem; two unreferenced return-only entries retain address names
because their semantic identities are not established. SetActorHealthToMaximum
copies the original halfword without clamping or effects and returns zero.
The main image and three game overlays contain no JAL/address-word references
to those other entries. Constructed indirect targets remain part of the audit.

Exact C coverage is 517 functions / 295,256 text bytes in 395 units. GAME.EXE
adds four functions / 44 bytes / four units, reaching 477 / 271,448 in 357 units.
Module totals, generated C data and six handwritten functions are unchanged.
The main inventory now has 520 provisional / 484 reviewed entries; the 36 still
marked candidate are all represented by existing C drafts (the DebugMenu draft
is already reviewed separately). The 37 main drafts remain nonmatching.
One SystemOut extent conflict, 36 unresolved calls and 329 data-pointer targets
still need final boundary classification. There is no whole-game completion claim.

The hurt-controller comparison was retried with the two comparison operands
reversed and with natural predecrement/named-loop forms. Reversal changes shared
tail code and shrinks the body; the other forms retain the original two shifted-
comparison differences. None replaces the existing draft. All thirteen image
comparisons, 27 tool tests and 194-file Python checks pass, together with exact
standalone comparisons for the four retained helpers. Continue substantial game/
engine recovery, including the game movie module and remaining controller matches.


The retained main helpers were committed as `8dc6671` (Codex). The game movie
streaming layer now has all eleven identified game-specific functions recovered
and matching: 1,876 text bytes in three units and eight read-only initializer
bytes. T1 OPMOVIE.C and SDK type definitions supplied verified algorithm/layout
leads; T2's smaller buffers, compact decoder, XOR toggles, 4500-count timeouts,
CD restart, upload suppression and volume behavior remain intact. The callback's
final four-byte difference resolved with an ordinary update of its stored image
index, independently of the saved index used for upload. No compiler-only
scaffolding or source padding was needed.

The module is registered with inherited main GP and a zero small-data limit.
Contiguous text review places its 2,900-byte MDEC/VLC library after the streaming
layer. The inventory has eleven provisional/reviewed game entries, 24 provisional
SDK entries, no gaps or conflicting extents, 24 external call targets without
entries and no unresolved data-pointer targets. SDK interior labels and module
data ownership still need review. Other movie modules remain separate targets;
their equal file sizes do not establish equivalent code or data.

The stream checker passes 536 retail/rebuilt/independently-linked-C cases: 51
setup/volume/open/close, 93 transport/header/VLC/timeout, 240 decode/restart and
152 slice/buffer/callback cases. Complete owned state/guards, helper arguments and
order, rectangles and returning ABI agree. This includes carried open/four-frame/
close flows, twenty-slice completion, signed dimensions/coordinate wrap, both
4500-attempt loop boundaries, header extremes and live pointer/read-mode changes.
CD transport, MDEC/VLC, allocation, GPU and audio are supplied leaves; completion
is supplied in lifecycle tests and the actual callback is checked separately.
There is no decoded-video, interrupt-timing or ordinary-play claim.

Exact C is now 528 functions / 297,132 text bytes in 398 units. GAME.EXE remains
477 / 271,448 in 357 units; event and data-module totals and the six handwritten
functions are unchanged. All thirteen image comparisons, 27 tool tests and
195-file Python formatting/lint checks pass. The existing 229 main-image movie
sequence cases also pass. Continue the 37 main engine drafts, five event drafts,
one equipment draft, SDK/data ownership, remaining nine images and full boundary/
ordinary-play validation. The complete goal remains active.


Movie streaming was committed as `7f824a7` (Codex). The complete attack-controller
draft was revisited using ordinary signed-range capture/guards, integer collision
indices, explicit/cast flag stores, local flag values and loop forms. Capturing
the signed action prevents the folded unsigned range test, but the saved-register
pressure, weapon spill and frame still differ. Flag variations either retain the
hoist or move it to the recoil constant. None is adopted; the verified draft and
its existing runtime evidence remain unchanged. The T1 MOTION.C attack/clash
paths were checked read-only; their substantially different control flow does
not justify replacing the T2 body.

Fourteen main-image program tables now have readable C ownership: 252 bytes of
actor-state/stealth/terrain data, 196 bytes of AI registration/combat parameters
and 116 bytes of item dispatch. All 64 function-pointer entries use the recovered
names, including repeated callbacks and the inert item handler. No extra sentinel,
clamping or dispatch fallback is introduced; following tables retain their exact
addresses. The 564 bytes are separate from text coverage and contain no assets.

The build/matcher/fixture linker supports explicit `.data` spans and separate data
sources. Data sources cannot claim functions or empty/partial text. Bounds,
alignment, overlap, exact section lengths and unowned-output rejection still
apply. The MIPS linker's synthetic relocation section is asserted empty. All
three independent data fixtures and standalone data matches pass, and the full
thirteen-image comparison is exact with all fourteen original symbol addresses.

The existing AI setup/input, actor dispatch/environment and item update/held-item
checks pass 5,608 owned cases. All 29 tool tests and 195-file Python checks pass.
Exact C text remains 528 functions / 297,132 bytes in 398 units, with three
additional data units / 564 initialized bytes. Main game remains 477 exact C
functions, 37 nonmatching drafts and six separately counted handwritten functions.
Continue the remaining engine/controller matches, broader program-data ownership,
SDK and other images, and complete boundary/ordinary-play validation. The full
goal remains active.


Dispatch/table ownership was committed as `9b41695` (Codex). The main physics
and map-object collision drafts were reviewed again. Captured/narrowed kind
locals, explicit masks and unsigned range comparisons still remove the retail
collision mask instruction; the draft remains 560 versus 564 bytes. Physics
still has the unexplained 24-byte stack-frame difference and twelve non-stack
instruction differences. Neither source is padded or replaced by a weaker match.
The 37 main drafts remain open.

TRIAL.EXE now has its first recovered engine batch: 28 exact C functions /
10,644 text bytes in 22 units. Existing main-image sources are compiled directly
at trial addresses, without duplicate C bodies or conditional algorithm changes.
The batch covers six motion/spline functions, terrain initialization/height/probe/
ray/traversal, collision registration/generation/iteration/nearby lookup, model
points/dimensions and movement/vector geometry. Every fixed instruction, field
offset and branch agrees; named call/global relocations are resolved separately.
The trial startup verifies GP 80083a44 and BSS 800841a0..800cc2c8. The engine's
spline basis, projection origin, terrain corners/transition table and format
strings also agree with the main image at their own addresses.

The relocation-only scan found 190 main C units with trial candidates, 182 unique;
these remain proposals outside the reviewed batch. The two vector-length bodies
are disambiguated by the cosine caller's actual JAL to 80040cd0. The other body
at 80051b20 is not claimed. The partial reviewed trial reference records all 28
adopted boundaries; no whole-image function denominator or SDK boundary is inferred
from the main executable's ordering. Trial-specific code, eight still-raw images,
SDK/data ownership and the complete indirect-call/boundary audit remain open.

The existing bounded machine accepts target GP/square-root addresses; the motion
fixture likewise accepts its target evaluator, publication and basis addresses.
Main defaults are unchanged. The trial checker reuses the original movement,
spline and pose cases and adds carried terrain/cache/probe/ray, contact iteration,
model dimensions and aliased distance-output cases. All 1,905 cases pass retail,
rebuilt and independently relocated C: 110 spline, 176 pose, 681 movement/direction,
358 terrain, 53 collision, 84 dimensions and 443 vector cases. Returning saved
registers, SP/GP and owned buffers/guards agree. File-loading terrain initialization,
normalized rays, collision generation, rendering and ordinary play are not newly
runtime-validated by this fixture; their matching code is tracked separately.

All thirteen full images still compare exactly. The 29 tool tests and Python
formatting/lint checks pass all 196 files. Main geometry and motion checks also
pass after the fixture parameterization. Exact C totals are now 556 image-local
function bodies / 307,776 text bytes / 420 text units; three additional data units
still own 564 initialized bytes. GAME.EXE remains 477 exact C functions, 37 drafts
and six separately counted handwritten functions. Continue substantial game/engine
recovery, the remaining controller matches, trial-specific boundaries and complete
runtime evidence. The full goal remains active.


The first trial engine batch was committed as `ea8290a` (Codex). The next shared
actor batch adds 32 exact C functions / 16,760 text bytes in 23 units, plus 290
read-only bytes. Recovered functions include actor lookup/aim, frame traversal,
state dispatch, collision sizing, action/velocity/root wrappers, recovery, weapon
management, rumble/carry, falling, wall entry/control, ledge/jump, defeat accounting,
splash/burn/shadow and positional voice/sound helpers. Main-image C sources remain
unchanged; target-specific bindings and section extents establish trial ownership.
UpdateAndDrawActors includes 24 reviewed scratchpad-stack instruction bytes.

All new named references agree with the existing trial bindings. Anonymous
rodata relocations identify the wall, ledge and splash switch tables at 800123e8,
800124a0 and 80012788. Their 46, 17 and six entries all target the corresponding
relocated instructions. The 14-byte burn initializer at 8001282c matches separately;
following alignment bytes are not claimed. The 240-byte command table at 8007913c
and 32-byte wall-angle table at 800792a8 also agree with main-image values. These
external tables remain disc-owned. The twelve actor-state callback slots retain
the trial's own targets; no main-image handler addresses are substituted.

The independent trial source fixture now places declared read-only/small-data
sections alongside relocated text within its owned reservation. It still checks
exact code-plus-data length and rejects unmodeled initialized-data units. The
actor checker passes 892 retail/rebuilt/independent-C cases: 126 action/overlay,
96 recovery, 252 jump, 378 wall/ledge and forty body-collision cases. It supplies
motion selection, commands, root-coordinate results and external action leaves;
actual action/contact wrappers, movement arithmetic and pool registration execute.
It checks selection fallbacks, player effort wrap, held/released transition gates,
signed-short collision dimensions, deferred removal and the wall item switch.
Caller-saved registers are clobbered by supplied leaves; returning saved registers,
SP/GP, complete owned records, helper order and guards agree. The initial wall
fixture used the wrong active-item byte; comparison with the existing fixture and
Actor layout corrected that test offset to 1b before the passing run. No C change
was needed or made.

The existing 1,905 trial engine cases still pass with all 45 source units linked
independently. All thirteen full-image comparisons, 29 tool tests and 197-file
Python checks pass. Trial is now 60 exact C functions / 27,404 text bytes / 45 units,
with 290 read-only bytes. Total exact C is 588 image-local bodies / 324,536 text
bytes / 443 units. Main remains 477 exact C, 37 drafts and six handwritten bodies;
main data ownership and the three game-module counts are unchanged.

Next review the trial UpdateActor caller at 8001ceb8 and neighboring unique engine
bodies, while continuing main controller matches and the broader boundary audit.
The partial trial reference is not a whole-image census. Newly matched lookup,
frame/dispatch, audio, equipment swapping, carry, falling, wall entry/jump start,
defeat, splash/burn and shadow functions are not newly covered in full by the
892-case fixture. Trial gameplay/rendering, other executable/module logic, SDK,
program data and full ordinary-play evidence remain unfinished. The complete goal
remains active.


Shared trial actor recovery was committed as `e2d71f7` (Codex). The distinct
UpdateActor body at 8001ceb8 now matches all 1,572 bytes as readable trial C.
Compared with the 1,568-byte main-game source, trial removes the water-avoidance
map exemptions and adds a post-pose distance gate for actor categories 00/10.
The extra gate includes the player, compares strictly against ModelDepthLimit*16,
and runs after pose and travel updates. Its category read uses the supplied actor;
its position read uses the then-current actor. Shared feet and tracking arithmetic
remain unchanged. No source padding, register bindings or instruction edits were
needed. The following physics body begins at 8001d4dc and remains unrecovered here.

The shared LoadModule/LoadDiscFile/BeginFileRead unit also matches: three functions /
328 bytes at 80015850. LoadModule obtains 800cc2c8 from the word at 80012804 and
sets the fixed destination before LoadFile. Reviewed callers pass the three trial
module path strings: mapmake at 80045508/80045578, datamng at 800499b0 and menulay
at 80052c0c. All three image specifications now record this load slot and inherited
GP 80083a44. The UpdateActor input call at 8001cf60 targets 800cc76c, offset 4a4 in
trial/datamng.bin; the actual module bytes begin the actor/input dispatcher there.
Module text boundaries, compiler profiles and complete bodies still need review.

The trial actor-update checker reuses the existing actor-tail record layout,
case builder, bounded arithmetic machine and ABI checks. It compares retail,
rebuilt and independently linked UpdateActor/file-read C across 1,103 cases:
320 water/order/context, 728 visibility/distance/live-callback, 43 feet/travel
and twelve module-handoff cases. Original integer distance maps a 17-unit X
separation to 16 in the SDK square-root table; the fixture now checks that result,
the strict equality boundary and 18-unit rejection explicitly. The C already
matched before this fixture correction. Suspended contexts, offscreen pose states,
player effort before culling, live actor-kind/current-context changes, foot-water
adjustment, helper order and owned guards agree.

Physics, input/module execution, state control, pose/projection, world coordinates,
terrain and file transport are supplied leaves in this checker. It does not prove
complete head-tracking coverage, actual module transport/execution, pixels or play.
Existing trial engine/actor fixtures remain separate. Main code and its 37 draft
boundaries are unchanged. Current exact C totals are 592 image-local functions /
326,436 text bytes / 445 units; trial is 64 / 29,304 / 47, with 290 read-only bytes.
Three main data units still own 564 initialized bytes. Continue trial module/input
recovery and unique engine variants, main controller matches, the full boundary/
SDK/data audit and ordinary-play validation. The complete goal remains active.

Verification for this increment passes all thirteen image comparisons, 29 tool
tests and 198-file Python lint/format checks. The existing 1,905 core and 892 actor
cases still pass with the expanded trial source set, making 3,900 bounded trial
cases across the three checkers. All 64 reviewed trial function symbols resolve
to their original entries. No new ordinary-play evidence is claimed.


Trial actor update and overlay loading were committed as `cd92df5` (Codex).
The first trial data-overlay batch now replaces 8,884 text bytes with 31 exact C
functions in 27 units, plus six read-only initializer bytes. Twenty-six bodies
reuse existing main executable/game-module C unchanged; five retain separate
trial behavior. SetupActorThinking omits the main map/difficulty overrides.
Sleep, approach, home guarding and flanking are actual eight-byte no-input
entries, verified through the original behavior table, not missing placeholders.
The shared bodies cover controller wrappers, alerts/radar, steering/commands,
distance, idle/wander/watch/investigate/flee, combat dispatch, combo, ranged/dog
combat, pursuit, terrain sampling and the attack-table loader.

The code region is 800cc50c..800d44d4: it follows the weapon-table path and damage
timer initializer and ends with SampleActorSurroundings before command data.
It has no GP operands; recompiling existing C with the verified G0 profile
recovers the absolute accesses without editing the shared algorithms. Relocation
comparison checks fixed operands/branches/field offsets and reconciles named
references with the existing trial bindings. The alert initializer is recovered
at 800cc504 (six bytes); following padding remains raw. The seventeen-entry
thinking table at 800d9980 identifies ambiguous empty bodies. Tables and other
program data remain disc-owned. The separate inventory now has fifty provisional
entries, 31 reviewed, no current gaps/extent conflicts or internal calls without
entries. Eighteen external call targets are outside the module inventory.

The trial independent-source linker now takes an image target/base/profile;
its existing executable default remains unchanged. The new AI checker reuses
the main AI record layout, ranged/dog edge-case generator and trial arithmetic/
ABI machinery. It passes 1,994 retail/rebuilt/independent-C cases: 456 ranged,
87 dog, 72 each for look/wander/watch/investigate/flee, 624 assignment/stubs,
36 alerts/radar, 420 carried sentry ticks and eleven controller/file handoffs.
Actual RNG, steering, combo and item code execute. The initial seed binding
missed the signed LO16 at SDK rand; correcting it to 800cbe38 makes the saved
LCG expectations and carried sequence agree. Recovered C was already exact and
did not change. Supplied action/voice leaves clobber caller-saved registers;
records, guards, helper/RNG order, returning saved registers and SP/GP agree.

All thirteen image comparisons, 29 tool tests and 199-file Python checks pass.
The existing 1,905 trial engine cases also pass after the fixture parameterization.
Total exact C is 623 image-local function bodies / 335,320 text bytes / 472 units;
the three separate main data units still own 564 initialized bytes. GAME.EXE
remains 477 exact C, 37 nonmatching C drafts and six handwritten bodies. Seven
images still have no C coverage. No full trial combat-dispatch/pursuit/terrain-
sampling runtime result, controller hardware, file transport, rendering or
ordinary-play validation is newly claimed by the AI fixture.

Next recover the trial-specific input dispatcher at 800cc76c (6,292 bytes),
player initialization at 800cc53c and connected sight/patrol/combat variants.
Nineteen trial data-overlay bodies remain outside C coverage. Continue the main
controller matches and full boundary/SDK/data/other-image audit as well; this
overlay milestone does not complete the full goal, which remains active.

The first trial data-overlay batch was committed as `5719530` (Codex).
The complete trial input dispatcher now has a readable draft at
`nonmatching/trial/datamng.bin/actor_input.c`. It retains the full 360-byte actor
copy for secondary player perception, writes an accepted copy through the live
CurrentActor after the sight callback, narrows visibility to a signed halfword
and increments the detection byte before concealment filtering. Trial differences
also include the earlier player forced-input override, category-10-only local
alerts, distinct injured kinds, no main-map tutorial overrides and detection
counting for categories e0/f0. The original extent is 6,292 bytes; the draft
compiles to 6,276. Only the phase-two radar branch differs after adjusting moved
internal targets: the original category-10 path retains an unused nearest-distance
load. No padding, volatile workaround or instruction edit is used. This body
remains outside exact-C coverage.

ThinkActorPatrol at 800d010c now matches all 900 bytes. It keeps the unconditional
integer distance call, escort following, alert pause/random turns, the 8,000-unit
axis limit, 120-tick distant call, strict 300-unit turn cone and forward-only
5,000-unit ledge guard with its missing-floor sentinel. It preserves the distinction
between the actor's embedded thinking angle and CurrentActorThinking. Executable
callers identify the mission flags at 800bad1e and escort state at 80083e68:
state two installs this patrol callback during alignment, and state three follows
the angle/tick gate. Names describe reviewed behavior, not unavailable debug symbols.

The trial AI checker now passes 2,406 cases, including 412 new patrol checks.
These cover fallback action/route ordering, forced-input precedence, aliased and
separate brains, signed alert/tick values, RNG order, distant calls, cached versus
actor position, wrapped distance arithmetic, follow radius and ledge limits.
The new input checker passes 930 cases: 178 reused main rows, 632 trial-specific
rows and 120 carried player updates. It checks accepted/rejected copied actors,
live callback context changes, detection-byte wrap, removed tutorial/category
exemptions, radar boundaries and forced turn/walk expiry with carried RNG/pad
history. Actual pad history, radar, alerts, steering, item selection, RNG and
integer distance execute; sight, terrain sampling, behavior callbacks, actions,
voice and route-input boundaries are supplied. These are owned instruction
fixtures, not ordinary-play evidence.

All thirteen image comparisons, 29 tool tests and 200-file Python lint/format
checks pass. The trial overlay now has 32 exact C bodies / 9,784 text bytes /
28 units, plus six read-only bytes; its fifty provisional boundaries include
33 reviewed entries (32 exact, one draft), with no gaps or conflicting extents.
Global exact C totals are 624 image-local bodies / 336,220 text bytes / 473 units.
Main game coverage and its 37 drafts are unchanged. Seventeen trial overlay
bodies still lack reviewed C. Next recover player initialization at 800cc53c,
route/sight/combat variants and the radar branch, then continue the main controller
matches and full boundary/SDK/data/other-image audit. The complete goal is active.

Trial escort patrol and the input draft were committed as `439fe42` (Codex).
GetActorPatrolInput now matches all 1,508 bytes at 800ced4c. Trial routes use a
signed direction field and a signed traversal step, rather than the main route's
turn byte and wait counter. A terminal sentinel either closes the route back to
zero or reverses it; reaching zero while moving backward restores forward travel.
Waypoint waits turn toward the stored direction, narrow their timers to bytes
and wait for animation loops. The retained range-checked SquareRoot0 call is
followed by an unconditional second call. Hazard avoidance uses embedded actor
terrain, cached AI flags and left-first side selection, preserving the original
division traps and separate actor/global context reads.

ThinkActorWait now matches all 1,224 bytes at 800d3774. Trial has no main e0/f0
alert override; after forgetting a target, mission modes three/four retarget
Actors[1] except for category 60. Executable readers establish the mission record
at 800bab18, with map selector at +204 and flags at +206. The header now records
that reviewed prefix, leaving its preceding bytes and full remaining layout
unknown. Using the field's actual record representation also preserves the
original store/read order; the earlier standalone-global draft hoisted the flags
read. The existing escort patrol still matches with the shared header.

The trial LoadMissionActors body at 800cc53c only creates/assigns the player,
sets difficulty two, resets AI/radar globals and derives sight ranges from the
live model-depth limit. Its complete draft is the correct 312 bytes, with eleven
stack offsets remaining different: original frame 232 bytes, readable C frame
40. No unused local arrays or padding were introduced. The main mission-loader
draft and the trial input radar gap are unchanged.

The new route checker reuses the existing AI machine, owned buffers, SDK math,
LCG expectations and main patrol/search edge-case patterns. Its 1,439 passing
cases comprise 547 route cases, 716 waiting cases, 56 initialization cases and
120 carried wrapper/route ticks. Four original divide-by-zero paths remain traps.
Callback identity is relocated for the independently linked waiting routine's
self-comparison, checked unchanged, then normalized before state comparison.
Creation and action changes are supplied boundaries; actual assignment, route,
steering, RNG and distance code execute. Records/guards, helper order and returning
ABI agree. No ordinary-play or full actor construction claim follows from this
owned fixture. Existing 2,406 AI and 930 input cases also pass.

All thirteen image comparisons, 29 tool tests and 201-file Python checks pass.
Exact C totals are 626 image-local bodies / 338,952 text bytes / 475 units;
trial/datamng.bin is 34 / 12,516 / 30, plus six read-only bytes. The inventory has
36 reviewed entries (34 exact and two drafts), fourteen remaining candidates,
no gaps or extent conflicts, and eighteen external calls outside its boundaries.
Continue the sight/corpse and blade/unarmed/heavy trial variants, source data
ownership and integration, alongside main controller matching and the complete
SDK/data/other-image audit. Full game recovery and ordinary-play evidence remain
open; the complete goal remains active.

Trial route/waiting recovery was committed as `7401e94` (Codex). The existing
main blade, unarmed and heavy controller sources now also rebuild the trial
bodies at 800d0e60, 800d1bf4 and 800d282c exactly: 3,476, 3,128 and 2,440 bytes.
Expanding the close-facing defense branch in each function removes a cross-branch
goto and preserves the original absolute-load control flow with the module's
G0 profile. The same source still matches all 3,364 / 3,052 / 2,360 main G8 bytes.
There are no target conditionals, register bindings, padding or instruction edits.
The trial ChooseActorCombatItem at 800d0e58 is an actual eight-byte empty body,
identified through these calls. It consumes no RNG and performs no selection;
the controllers retain their normal fallback attacks, guards and direct item use.

The new combat checker reuses the main melee rows and the existing trial AI
machine. Its 4,661 cases include 1,062 heavy, 1,445 blade and 1,364 unarmed rows,
seventy empty-chooser checks and 720 carried combat-dispatch ticks across all six
weapon-table slots with aliased/separate thinking records. Main item-choice
odds/trap expectations are adapted to the actual trial stub, while the blade
difficulty-minus-one division trap remains. Retail, rebuilt and independently
linked module C agree on owned state, helper order, RNG and returning ABI. The
actual chase, combo, command, item, steering and RNG code executes; action/voice
remain supplied. Main melee checks pass all 3,864 existing cases; trial AI,
input and route checks remain at 2,406, 930 and 1,439 passing cases. These are
instruction fixtures, not ordinary-play evidence.

All thirteen image comparisons, 29 tool tests and 202-file Python checks pass.
Trial data coverage is now 38 exact C bodies / 21,568 text bytes / 34 units,
plus six read-only bytes. Its inventory has forty reviewed of fifty provisional
boundaries, including the two unchanged drafts, and ten unrecovered candidates;
no gaps or conflicting extents, eighteen external call targets. Total exact C
coverage is 630 image-local bodies / 348,004 text bytes / 479 units. Main coverage
and its remaining drafts are unchanged. Continue trial corpse/sight/chase and
remaining input/initializer matches, the main controller drafts and the complete
SDK/data/other-image audit. The full goal remains active.

Shared trial melee recovery was committed as `cd2de49` (Codex). The remaining
trial perception and corpse algorithms now have reviewed C. Sight (1,840 bytes),
chase input (432) and victory (352) reuse the existing main drafts without source
changes. Their only trial differences are 37, fourteen and six stack-offset
instructions respectively. The new 708-byte trial corpse-reaction draft differs
in 21 saved-register assignments. It alerts for main-exempt kinds 6a..6e and
always installs ThinkActorLookAround at arrival/timeout, consuming no idle-choice
RNG. Corpse discovery also removes both main kind-6a..6e exemptions; its complete
draft is 1,156 versus 1,168 original bytes, with frame/saved-register/scheduling
differences. None of these five drafts increases matching C coverage.

Trial confusion at 800d0bb4 is an actual empty body, called by input dispatch at
800ccd98. Four other eight-byte zero-return entries at 800cf630, 800cf638,
800d0490 and 800d0bbc now have exact C under address-based names. No direct
call/jump or literal function pointer to these four was found in TRIAL.EXE or
its three modules; their semantic identities remain unresolved. These are
retained entry bodies, not inserted padding or guessed behavior.

The new perception checker passes 1,404 retail/rebuilt/independent-source cases:
243 sight, 88 corpse discovery, 227 corpse reaction, 540 victory, 96 chase,
120 empty-entry and ninety carried victory ticks. It reuses the existing main
owned rows, now exposed without changing their original checks. Actual direction,
distance, steering, alerts and RNG execute; cover, terrain rays, actions and
voice remain supplied boundaries. Owned buffers/guards, callback identity, ray
arguments, memory/alert publication, original traps and returning ABI agree.
Main sight, discovery and alert-program checks pass unchanged, as do the existing
2,406 trial AI and 930 input cases. No ordinary-play claim follows.

All thirteen image comparisons, 29 tool tests and 203-file Python checks pass.
Every one of the current fifty trial data-overlay boundaries now has reviewed
source: 43 exact C bodies and seven complete drafts, covering its 32,712-byte
identified text region. Four names and the complete data/integration audit remain
open. Exact module C is 21,608 text bytes / 38 units, plus six read-only bytes;
global exact C is 635 image-local bodies / 348,044 text bytes / 483 units.
Main coverage and its 37 drafts remain unchanged. Continue the unresolved matching
work and shared trial engine recovery, then the editor modules and all remaining
images/SDK/data. This module source milestone does not complete the full goal.

The perception/source census was committed as `fd2fa08` (Codex). Shared trial
engine recovery now adds nineteen exact bodies in twelve existing main C units:
cleanup registration, file initialization/loading/existence, pack lookup, read
polling, filename hashing, pointer-bundle relocation/freeing and the complete
pad setup/reset/read/history/command/vibration set. All 4,296 new text bytes
and the seven-entry, 28-byte pad dispatch table match. Source bodies are reused
unchanged; trial calls, globals and GP references are verified independently.
The actual SDK pad-update consumer at 8006f320 reads/clears 800838ec, rather
than a guessed GP-relative counterpart. Independent pad initialization registers
its own relocated stop callback, which the fixture verifies before comparison.

The new I/O checker reuses the existing main pad/hash/pack/cleanup and poll rows
with target bindings. Its 1,310 passing cases include 517 input, eight history,
31 vibration, 342 port-decoder, seven pad lifecycle, 333 hash, seven pack, three
cleanup, 35 polling, ten pointer-bundle and seventeen load/existence cases,
plus command recognition/injection. The polling rows include two carried twelve-step
seek/error/retry/read/completion sequences, with fixed and allocated buffers.
Actual hash/string/formatting, RNG, pad-update consumption and sector-to-BCD
conversion execute; SDK transport, disc lookup, error publication and allocation
are supplied. Owned records/guards, helper arguments/order and saved-register/
SP/GP return behavior agree across retail, rebuilt and independently linked C.
These checks do not establish actual disc/controller I/O or ordinary play.

Existing main pad/file checks pass, as do 1,905 trial engine, 892 actor and
1,103 actor-update cases with the expanded independent source set. All thirteen
images compare exactly; 29 tool tests and 204-file Python lint/format checks pass.
TRIAL.EXE is now 83 exact C bodies / 33,600 text bytes / 59 units, plus 318
read-only bytes. Global exact C is 654 image-local bodies / 352,340 text bytes /
495 units. Main and overlay coverage/drafts are unchanged. Next continue the
shared model/graphics and allocator/audio engine recovery, the remaining
main/trial matches and the complete boundary/SDK/data/other-image audit. The
full-game goal remains active.

Trial controller/file recovery was committed as `52bf9f1` (Codex). Shared trial
allocation/model recovery now adds sixteen exact C bodies / 3,552 text bytes /
seven units: all five heap functions, model-part initialization and both rotation
orders, model construction/freeing, point/sprite projection, draw dispatch and
sprite construction/drawing/freeing. The main allocator implementation now lives
in one shared include, with each executable declaring its actual arena/capacity.
Trial uses 800db000 / 483fe words; main retains 80141000 / 2ebfe. Both exact image
builds verify the unchanged algorithm. The ambiguous 32-byte free wrapper is
identified by the caller at 8001c668/8001c674, which creates then frees the same
model. All seven draw-switch words at 80012114 match and relocate independently.

The separate trial color-effect draft preserves its blue wrap and zero-to-255
rule, rather than the main 247 cap. It is the correct 264 bytes with four
constant/address setup instructions reordered; arithmetic, stores and branches
otherwise match. The existing complete main color-table draft also applies to
the 308-byte trial body and compiles to 292 bytes, with original frame/register/
scheduling differences unresolved. Neither draft increases matching coverage.
The trial executable's partial inventory is now 101 reviewed entries (99 exact,
two drafts); this is not a complete SDK/editor boundary census.

The new checker reuses the existing allocator, model, sprite and projection
fixtures through explicit target bindings. All 339 cases pass retail, rebuilt
and independently linked source: 32 allocator, thirteen color transitions, six
carried color steps spanning all 256 blue values, eighteen coordinate, sixteen
model creation/release, fifteen sprite construction, 38 projection, 21 projected
sprite, 132 draw-dispatch and 48 carried model-lifetime operations. Actual heap,
string, coordinate initialization, rotation, texture-page and work-base code
execute; matrix/projection and polygon/sprite submission remain supplied.
Eight cycles create two models sharing a relocated header, draw them in different
modes and free in alternating order; the free list coalesces and retained model/
header state agrees. Source code and scratch data occupy separate reservations.
Older motion fixtures retain their explicitly supplied coordinate-publication
leaf; this checker enables actual coordinate C. These are owned instruction
checks, not complete rendering or ordinary-play evidence.

The existing main memory/model/drawing/graphics/file checks pass, along with
1,905 trial engine, 892 actor and 1,310 I/O cases. All thirteen image comparisons,
29 tool tests and 205-file Python lint/format checks pass. TRIAL.EXE is now
99 exact C bodies / 37,152 text bytes / 66 units plus 346 read-only bytes;
global exact C is 670 image-local bodies / 355,892 text bytes / 502 units.
Main exact coverage and its drafts remain unchanged. Continue the main matching
work, shared trial audio/graphics/effect engine, full boundary/data/SDK audit and
remaining images. The complete-game goal remains active.

The allocator/model increment was committed as `6f7f43b` (Codex). A main-game
boundary audit now records the 36 previously unlisted complete drafts alongside
the already-reviewed debug menu. Both the spim-only inventory and the existing
JP Ghidra proposals reconcile to the same 520 reviewed game-region bodies:
477 exact C, six handwritten assembly and 37 nonmatching C. No matching coverage
increases. The raw spim extent conflict at 80014acc remains visible: its proposed
1,048-byte SystemOut window merges the separately reviewed 36-byte SystemOut
and 1,012-byte DebugMenu. This explains that conflict without rewriting evidence.

Inventory output now annotates unresolved calls with their containing body and
unresolved pointer words with their declared source-data owner, section, source
kind and whether the target is in that same unit's text. Original unresolved
rows remain present. The 226 main-game interior targets occupy 534 pointer words:
473 words belong to exact C units' own switch tables; the remaining 61 are the
23 attack and 38 hurt switch entries in the two nonmatching drafts. Original
bounds checks and indirect jumps confirm those two tables. The separate 103
SDK interior targets / 293 words still need SDK review.

The 36 calls without spim entries consist of 26 SDK boundary candidates and ten
overlay calls. All 26 SDK entries appear in the existing Ghidra proposals. Eight
overlay targets already have game/module source bindings; the other two are
movie-module SDK callback routines called by StUnSetRing's alternate branch.
This classification does not prove that branch is reached during ordinary play.
Adding Ghidra leaves 941 provisional SDK entries, 281 SDK extent conflicts and
110 SDK gaps; it does not establish a final SDK function count. The full SDK,
indirect-call, data ownership, other-image and ordinary-play audits remain open.

All thirteen image comparisons, thirty tool tests and 205-file Python lint/format
checks pass. Main and global exact coverage remain 477 and 670 bodies. Continue
main matching and shared trial game/engine recovery. The full goal remains active.

The main boundary audit was committed as `f5894c7` (Codex). Trial audio recovery
now adds fourteen exact C functions / 2,644 text bytes / eleven units across
80016cb8..8001770c: initialization/shutdown, master/effect/reverb controls, bank
loading, stereo sound effects, XA archive/selection/update/stop/resume/volume
and decoded-signal measurement. Thirteen functions reuse ten existing main
units unchanged, with independently verified trial globals, SDK calls and GP.
The five-word XA dispatch table at 80012100 matches and relocates with the code.

The 396-byte trial bank loader omits the main game's 84-byte map-reverb switch
and uses `o:\cdimage\trial\sound\`. Its remaining algorithm is shared with main
through `src/shared/audio_bank.inc`; the main wrapper enables the campaign reverb
block. Both images remain exact, with no padding or compiler-only state. Menu
bank selection, mute/close/free order, header/sample sizing, SPU error handling,
buffer resize, VSync delay and saved-volume restoration retain their source rules.

Existing audio fixtures now accept explicit target bindings and retain their
main defaults. The new trial checker passes 2,416 cases: 620 cooldown/panning,
72 volume/reverb, eight setup/shutdown, 139 bank loading, six bank callback
mutations, nine carried bank-lifetime steps, 25 XA volume/archive, 22 track
selection, 383 seek/retry/update, five XA callback mutations, nineteen carried
playback steps and 1,108 decoded-signal rows. Actual allocator, formatting, sine
and CD-position arithmetic execute in retail, rebuilt and independent C;
file contents, SPU/CD operations and cleanup/VSync registration are supplied.
These checks do not establish audible hardware playback or ordinary play.

Main audio/bank/XA and AI assignment/input regression checks pass. Existing trial
engine, actor, I/O and model checks pass 1,905, 892, 1,310 and 339 cases. All thirteen
image comparisons, thirty tool tests and 206-file Python lint/format checks pass.
Trial reaches 113 exact C bodies / 39,796 text bytes / 77 units plus 366 read-only
bytes, with two color drafts outside matching coverage. Its partial reference
has 115 reviewed boundaries; a whole-trial census remains open. Global exact C
is 684 image-local bodies / 358,536 text bytes / 513 units. Main remains 477 exact
C, six handwritten assembly and 37 drafts. Continue the remaining main matches,
shared trial graphics/effects, complete trial/editor inventory and all remaining
image/SDK/data/runtime work. The complete-game goal remains active.

Trial audio recovery was committed as `ae31702` (Codex). Trial graphics recovery
now adds nine exact C functions / 3,016 text bytes / seven unchanged main units:
loading-screen display, graphics initialization, both presentation/page routines,
TIM loading, TIM bundles and background construction/drawing/release. All fixed
instructions and named trial relocations agree. A separately counted 108-byte
handwritten ordering-table compactor also matches, with its signed high-count
test and trailing-empty-link behavior retained. Independent fixtures now assemble
declared assembly sources directly, using the same source-kind checks as builds.

The new trial graphics checker reuses main TIM, sprite, background, graphics-init,
presentation and DMA-chain fixtures with explicit target bindings. Its 1,631
passing cases include 48 TIM/palette, fifteen sprite, six bundle, two loading-screen,
78 background, 1,365 presentation-policy, twenty presentation-callback, twenty
initialization-default, six initialization-callback, ten initialized-frame,
eighteen compaction/descriptor, 21 carried late-frame and 22 DMA-chain cases.
Actual allocator, SDK TIM parsing/texture-page math, work pointers, table
descriptors and source compaction execute; GPU submission, low-level table fill,
VSync, font/hardware setup and file contents are supplied. No rendered-pixel,
hardware timing or ordinary-play claim follows.

Main graphics/background/presentation/init/ordering checks pass. Shared-helper
regressions pass file-pack ownership, actor-layout lifetimes, mission loading/
failure and effect resource construction. Existing trial engine, model and audio
suites pass 1,905, 339 and 2,416 cases with the expanded independent source set.
All thirteen images compare exactly; thirty tool tests and 207-file Python
lint/format checks pass. Trial reaches 122 exact C functions / 42,812 text bytes /
84 C units plus 366 read-only bytes, one 108-byte assembly body, and two color
drafts. The partial trial reference now has 125 reviewed boundaries; it is not
a complete trial/editor census. Global exact C reaches 693 image-local bodies /
361,552 text bytes / 520 units. Main matching coverage and its 37 drafts remain
unchanged. Continue remaining main matches, shared trial effects, trial-specific
boundaries/editor modules and the complete SDK/data/runtime/other-image work.
The full goal remains active.

Trial graphics recovery was committed as `b82cf25` (Codex). Trial effect recovery
now adds thirteen exact C bodies / 2,552 text bytes / seven units. Twelve reuse
unchanged main reset/pool and texture sources. DrawEffects at 8002f444 shares its
algorithm through `src/shared/effect_dispatch.inc`, with the main wrapper enabling
the campaign map-effect call omitted by trial. Trial is 288 versus main's 304
bytes, including the same 48 reviewed scratchpad-stack instruction bytes. The
three preceding eight-byte empty entries remain unowned; their semantic identity
is not inferred from their proximity. The ambiguous reset-wrapper candidate is
resolved by its actual ResetEffects target and caller at 8004b6cc.

Existing pool, dispatch and texture fixtures now accept explicit trial bindings
while preserving main defaults and borrowed observers. The new trial checker
passes 2,786 retail/rebuilt/independent cases: six resets, 139 pool-lifetime steps,
fifteen exhaustion boundaries, three duplicate registrations, 64 constructor/reset
rows, nine texture-removal lists, 288 mutable-list/weather dispatches, 970 animation
returns/28 traps, 430 scroll returns/eighteen traps, and six constructions plus
810 carried ticks. The latter execute the retail handler table, actual scratchpad
stack changes and real texture callbacks across timer wrap and signed tick wrap.
The packet observer now reads scratchpad-local rectangles at their physical
address instead of masking them into RAM. It still supports the existing main
map-model observer. Slot-62 exhaustion, recursive double clears, stale list links,
adjacent-removal behavior and partial submissions before arithmetic traps remain.

Main pool/map-dispatch, packet/screen/texture, map-model, water and sprite checks
pass. Trial engine and graphics regressions pass 1,905 and 1,631 cases with the
expanded independent source set. All thirteen full-image comparisons, thirty tool
tests and 208-file Python lint/format checks pass. These are instruction/state
checks; no new ordinary-play or GPU-output claim is made.

Trial totals are 135 exact C bodies / 45,364 text bytes / 91 C units plus 366
read-only bytes, one separate 108-byte assembly body and two nonmatching color
drafts. The partial trial reference has 138 reviewed entries; no complete census
is claimed. Global exact C is 706 image-local bodies / 364,104 text bytes / 527
units. Main remains 477 exact C, six handwritten assembly and 37 drafts. Continue
main matching, trial effect resources/screen and particle routines, trial-specific
and editor boundaries, SDK/data ownership, all remaining images and ordinary-play
validation. The full goal remains active.

Trial effect-pool/dispatch/texture recovery was committed as `1e8ae99` (Codex).
The next increment adds nine exact C functions / 6,116 text bytes / seven units:
InitEffects, three texture-template builders and five screen-blend routines.
All reuse unchanged main sources, with fixed instructions and every named trial
relocation verified. Trial retains `o:\cdimage\game\effect\effect.arc` at
80012808. The original SDK packet and 36-byte ClampInt dependencies remain raw,
outside C totals; the color-blend body has no direct JAL in the trial image.

The new trial screen/resource checker passes 1,585 retail/rebuilt/independent
cases: 22 pattern initialization, 304 patterned overlays, 210 color overlays,
167 mask/framebuffer, 720 texture-template rows, eighteen allocation/archive/TIM/
reset sequences (36 initializations), and 144 screen submissions interleaved with
those initializations. Repeated loads retain templates and old pools, honor the
pending/deferred flags, relocate/archive-free in order and preserve the original
sprite/quad narrowing and palette rules. Screen checks retain unknown-pattern
cache behavior, signed tick-wrap gating, both framebuffer pages, packet-merge
length limits and complete scratch/ordering/work-buffer guards. Real allocator,
bundle/TIM helpers, template builders, pool reset and SDK packet commands execute;
file acquisition and GPU upload/synchronization are supplied. No pixels or
ordinary-play evidence is implied.

A main story-resource regression exposed an existing cooperative-constructor
mismatch: MotionMachine passes sqrt_address through ThinkingMachine, which did
not accept it. ThinkingMachine now forwards that explicit parameter to Machine,
retaining defaults. Main story resources/motion, AI/input, item resources and map
object loading checks pass after the fix. Other shared defaults remain available.

Main screen/resource and template-helper regressions pass. Trial effects, models,
engine and graphics pass 2,786 / 339 / 1,905 / 1,631 cases with the expanded
independent source set. All thirteen images compare exactly; thirty tool tests
and 209-file Python lint/format checks pass.

Trial reaches 144 exact C bodies / 51,480 text bytes / 98 C units plus 366 read-only
bytes, one separate 108-byte assembly body and two color drafts. Its 147 reviewed
reference entries remain a partial census. Global exact C is 715 image-local
bodies / 370,220 text bytes / 534 units. Main matching coverage remains 477 C,
six handwritten assembly and 37 drafts. The independent trial source set now
occupies 0xfb00 of its 0x10000-byte reservation; future larger batches need tighter
source placement or an explicitly checked reservation change without overwriting
fixture state. Continue remaining main matches, trial particle/weather engines,
trial/editor boundaries, SDK/data ownership, other images and ordinary-play
validation. The full goal remains active.

Trial resource/screen recovery was committed as `7a39a52` (Codex). The next
increment adds nineteen exact C functions / 5,832 text bytes / nine units for
weapon trails, point/rectangle construction and bursts, particle updates,
effect transforms and seven primitive packet writers. All reuse unchanged main
sources. The rectangle initializer's instruction shape also matches the point
initializer; its separate tables and the complete point/directed unit resolve
the identity. No direct trial call to InitRectangleBurst has been identified.
The 480-byte point/rectangle table block matches main but remains raw data.

The existing pool, water, point, burst, trail and packet fixtures now accept
explicit trial bindings while preserving main defaults. The new trial particle
checker passes 2,725 retail/rebuilt/independent cases: six constructors, 48
transforms, 240 updates, 192 weighted and 120 directed bursts, 48 trail samples,
240 decay rows, six quad rows, six real pool lifetimes, 756 primitive/alias,
845 texture-page and 54 consecutive-packet cases, plus 164 carried operations.
The latter comprise two creations, 48 samples, two stops and 112 dispatch ticks.
Real allocation, handler-table/scratchpad dispatch, trail updates, primitive
writers, work pointers and removal execute. Natural decay submits 264 packets
and retires at tick 39; a forced finished flag submits 198 and retires at tick 24,
with work-buffer publication checked before unlinking. Whole owned state,
packet/ordering links, scratchpad guards and returning ABI are checked. Point
projection/SDK matrix composition and final tile calls are supplied; the carried
trail state uses the existing retail boundary harness and independent packet
expectations. These are instruction/state checks, not ordinary-play evidence.

Independent trial source units now use sixteen-byte spacing instead of 256,
retaining sixteen-byte data alignment and the checked 64-KiB reservation.
All 108 units occupy 80180000..8018e460, without moving fixture state or changing
the linked game images. Trial engine, actors, I/O, models, audio, graphics,
effects, screen/resources, AI, routes, perception, combat, actor-update and input
regressions pass with this placement. Main water/point/burst/trail/pool, packets,
quad/sprite, geometry, map-model and screen regressions pass with the shared helper
changes. All thirteen images compare exactly; thirty tool tests and 210-file
Python lint/format checks pass.

Trial exact coverage reaches 163 C functions / 57,312 text bytes / 107 units,
plus the unchanged 366 read-only bytes, separate 108-byte assembly body and two
color drafts. Its 166 reviewed reference entries remain a partial census.
Global exact C reaches 734 image-local functions / 376,052 text bytes / 543 units.
Main coverage remains 477 C, six handwritten assembly and 37 complete drafts.
Continue remaining main matches and shared trial sprite/movement/weather engines,
trial/editor boundaries, SDK/data ownership, other images and ordinary-play
validation. The full goal remains active.

Trial particles/trails/packets were committed as `8e562cb` (Codex). The next
increment adds ten exact C functions / 6,076 text bytes / ten units for sprite
construction/dispatch, movement trails, smoke/flame/dispersing construction and
dust/ember/dispersing motion. Nine reuse unchanged main sources. The trial smoke
callback at 80032780 is an empty return, assigned by the large/fast smoke
constructors; a separate eight-byte trial C body preserves it. Source identity
is supported by the constructor assignments and exact boundaries/instructions.

Existing sprite and emitter fixtures now accept target bindings and independently
linked source, retaining main and private-replay defaults. Physical stack reads
support actual scratchpad dispatch. Owned sprite image descriptors now occupy
80160008 rather than overlapping the independent source reservation at 80180000.
The new trial checker passes 2,652 cases: three constructors, 567 movement trails,
216 smoke, 189 flame, 189 dispersing, 102 alias/unused-null cases, 1,243 motion
returns, 22 division traps and 121 carried operations. Actual pool, RNG, geometry,
rotation, effect dispatch and removal execute; projection and final sprite
submission are supplied. Construction checks retain exhaustion/double clears,
source destruction by allocation, ordered registration and every RNG entry seed.

Nine mixed effects run across 112 DrawEffects ticks with the retail handler table
and scratchpad stack, checking 957 submissions, shared templates, list/cursor
state, signed tick wrap, flame UV publication, guards and returning ABI. At tick
95 only the two records using empty smoke motion remain, with their complete
constructor payloads unchanged. An owned age mutation at tick 96 exercises their
normal dispatcher expiry and adjacent removal, followed by empty-list frames.
These are CPU instruction/state checks, not ordinary-play evidence.

Main sprite, quad, weather/drawing, blood construction, paper, fragment, ambient
and story-face/image/flame regressions pass. Trial engine, actors, I/O, models,
audio, graphics, effects, screen/resources, particles, AI, routes, perception,
combat, actor-update and input regressions pass. All thirteen images compare
exactly; thirty tool tests and 211-file Python lint/format checks pass.

Trial reaches 173 C functions / 63,388 text bytes / 117 units, plus unchanged
366 read-only bytes, one separate 108-byte assembly body and two color drafts.
Its 176 reviewed entries remain a partial census. Global exact C is 744
image-local bodies / 382,128 text bytes / 553 units. Main coverage and its 37
drafts remain unchanged. The 118 independent trial units occupy
80180000..8018fc50, leaving only 0x3b0 bytes in the checked reservation. Before
further large trial batches, revise and verify fixture source placement/selection
without overlapping state or weakening independent coverage. Continue main
matching, remaining trial blood/weather/ripple and specific engine/editor bodies,
SDK/data ownership, all images and ordinary-play validation. The full goal
remains active.

Trial sprites were committed as `977318f` (Codex). The independent source pack
had only 0x3b0 bytes left, so verification storage is now separated from game RAM.
All declared trial units compile into 81000000..8100fc50 within an explicit
one-MiB instruction-test arena. The original two-MiB RAM map, GP, heap, stack,
scratchpad and fixture data remain at their existing addresses. No functions
are omitted from the independent source set. This changes no game source,
retail image layout, source coverage or runtime architecture.

The existing instruction machine now loads source into either original RAM or
the separate arena, rejecting out-of-range spans before mapping/writing. Shared
memory helpers preserve existing RAM aliases and recognize the arena's physical
and KSEG addresses, including source constants passed to observed boundaries.
Trial and shared pool/graphics/audio/resource loaders use this source loader.
Perception drafts share the arena; the route initializer draft retains its RAM
location and an actual interval-overlap check. Existing callback/entry/trap
relocation behavior is retained.

Three new owned machine tests execute code above the old 64-KiB limit, read its
constants, call back into RAM, preserve GP/SP and low-RAM alias contents, check
KSEG aliases and reject overflowing source spans without mutation. Main geometry,
motion, pad, files, memory, system and volume checks pass. Every trial suite passes:
engine, actors, I/O, models, audio, graphics, effects, screen/resources, particles,
sprites, AI, routes, perception, combat, actor-update and input. This is fixture
validation, with the existing device/rendering boundaries and no ordinary-play
claim. Exact C remains 744 image-local functions / 382,128 text bytes / 553 units.
All thirteen image comparisons pass, along with 33 tool tests and 212-file
Python lint/format checks.

Next weather evidence: trial InitRain is 80035d54..80035e3c (232 bytes), followed
by SetRainDensity at 80035e3c..80035e90 (84). The original initializer stores
the thunder mode at GP+3b6 (80083dfa), sets DrawRain at GP+840 and unconditionally
clears WeatherAfterUpdate at GP+848. It omits the main's 80-byte sequence-kind /
positive-mode selection of UpdateThunder. Shared rain drawing/reset, weather
controls and snow units have previously located relocation-only candidates.
Recover this complete weather cluster next, then blood/ripple engines and the
remaining main matches, trial/editor boundaries, SDK/data, other images and
ordinary-play work. The full goal remains active.

The independent fixture arena was committed as `6ab1c52` (Codex). The complete
trial rain/snow/thunder cluster now adds twelve exact C functions / 2,688 text
bytes / seven units at 80035d54..800367d4. Six units share unchanged main source.
Rain initialization shares one implementation with a campaign-only thunder gate:
its input is stored as the halfword weather mode, then reset to base density.
Both main and trial compile exactly with the recovered int parameter. Trial's
232-byte initializer always clears WeatherAfterUpdate, omitting the main's
80-byte sequence-kind/positive-mode selection. Snow retains a previous callback.

The existing weather/state/drawing fixtures now take image bindings and support
independently linked source, original trap locations and scratchpad observations.
Main regressions retain all previous cases. Trial passes 12,628 original/rebuilt/
independent cases: 112 initializations, 195 controls, 42 density stops, 10,317
thunder ticks, 112 resets, 858 drawing returns, two scale stops and 990 carried
operations. Six initialized rain/snow sequences each run 160 real DrawEffects
ticks, including density reduction, four disabled ticks, re-enabling and clear.
They check 42,554 supplied line/sprite submissions, six flashes and two sounds,
all owned state/guards, RNG and terrain-query order, flame UV changes and ABI.
Rain/snow use the scratchpad stack; retained thunder runs on the normal stack.
Actual allocator, transforms, movement, model updates and resetters execute.
Terrain, matrix/projection, final drawing and thunder flash/audio remain supplied;
no captured-weather, GPU-pixel or ordinary-play claim is made.

Trial reaches 185 matching C functions / 66,076 text bytes / 124 C units, plus
366 read-only bytes, one separate 108-byte assembly body and two color drafts.
The 188 reviewed reference entries remain a partial census. All 125 independent
units now occupy 81000000..81010700, beyond the former 64-KiB reservation, with
the full source set retained. Global exact C is 756 image-local functions /
384,816 text bytes / 560 units. Main coverage and its 37 drafts are unchanged.
All thirteen images compare exactly; main weather/drawing and every existing
trial suite pass, as do 33 tool tests and 213-file Python lint/format checks.

Continue remaining trial blood/ripple and specific engine/editor bodies, the
main matching drafts, SDK/data ownership, other images and ordinary-play
validation. The full game remains the active goal.


Trial weather was committed as `be55d12` (Codex). Twenty-one blood/impact/water
units now share the verified main C unchanged, adding 12,324 exact text bytes.
Sixteen blood/impact bodies occupy 9,104 bytes within 800339bc..80035d54; the
intervening 80035804..8003580c jr-ra/nop body stays unowned without a verified
identity. Five water bodies occupy 800376c8..8003835c (3,220 bytes). Construction,
dispatch, airborne/wall/ground/water/submerged behavior, pools/corpse placement,
broad/narrow impacts, directional/hit/emitted blood, ripples, spray and composite
splashes retain original arithmetic, lifetime, aliasing, padding, RNG and traps.

The existing water/surface/blood fixtures now accept trial symbols/GP and the
complete independent source set. Reused owned cases pass alongside 180 corpse
wrapper cases covering signed Y lowering, VECTOR padding, terrain/materials and
allocation/eviction. Four carried sequences perform 28 real spawns and 1,320
actual DrawEffects ticks, checking 20,573 submissions, all four blood contact
transitions, natural removal, complete owned state, list/free-slot behavior,
RNG/phase, handler selection, flame UV changes, ABI and 512-byte scratchpad guards.
Total trial surface verification is 6,798 cases/operations. Allocation, weighted
bursts, movement/normalization, transforms and contacts execute; terrain replies,
projection/composition, final drawing and sound remain supplied. The corpse
wrapper cases supply the posed model point. Shared observation helpers now
preserve actual scratchpad memory, verified by an owned CPU-store/alias test.

Main replay retains all existing water construction and ripple/pool/blood
records, including 55,990 ripple updates, 38,917 pool updates, 50,824 blood updates,
303 sounds and all 1,200 construction records / 2,270 calls / 7,475 descriptors.
The main blood/construction replays execute actual disc terrain queries. This is
main-image instruction evidence, not trial captures or ordinary-play proof.

Trial reaches 206 C functions / 78,400 text bytes / 145 C units, with unchanged
366 read-only bytes, one separate 108-byte assembly body and two color drafts.
Its 209 reviewed reference entries remain a partial census. The 146 independent
units occupy 81000000..81013770. Global exact C is 777 image-local functions /
397,140 text bytes / 581 units; main coverage and its 37 drafts remain unchanged.

Next shared candidates include trial hit sparks, quad construction/drawing,
fragments and ambient water/impact effects. Verify those against their actual
trial callers/data, including any empty or changed callbacks; 51 prior shared
candidates remain outside trial ownership. Continue the remaining main matches,
trial/editor census and logic, SDK/data, other images and ordinary-play work.
The complete-game goal remains active.


All thirteen exact-image comparisons and the broad main/trial regressions pass
with the complete 146-unit independent trial set. The retained private main
records pass as detailed above. All 34 tool tests and 214-file Python lint/format
checks pass. Source/SDK/data recovery and ordinary play remain unfinished.


Trial surfaces were committed as `0cf96d0` (Codex). Six more units now share the
unchanged verified main C: hit sparks, quad construction/drawing, fragment
construction/drawing and ambient ripple/impact emission. They add eight matching
functions / 2,696 text bytes plus a 32-byte identity-matrix initializer at
8001283c. Actual trial calls/data and the original handler-table entries establish
the bindings; the shared fragment initializer at 80038488..80038b40 remains a
complete nonmatching draft, with the same 30 differing words as the main body.
Its source is reused from nonmatching/game.exe/fragment_init.c, without a duplicate
body or inclusion in exact C coverage.

The existing quad, fragment, ambient and hit-spark expectations now accept image
bindings and independent source. Trial scene effects pass 1,435 owned cases /
operations: 42 fragment construction/exhaustion/trap cases, 240 fragment drawing
cases, 62 direct lifetime ticks, three quad allocations, 576 quad drawing cases,
320 ambient ripples, 36 ambient impacts, 63 hit-spark construction/alias cases and
93 carried operations. The carried sequences create a full 64-fragment system and
two quads, then run 64 and 26 actual DrawEffects ticks, including empty frames
after natural removal. They check 2,647 fragment packets, 48 quad submissions,
heap coalescing, effect list/free slots, RNG, callback order, flame UV updates,
returning ABI and 512-byte scratchpad guards. Projection/camera composition,
terrain replies and final quad/sprite drawing are supplied boundaries; actual
allocation, SDK matrix stack, normalization, cross products, rotation/multiplication
and fragment packet writing execute. No trial capture, pixels or ordinary play
is claimed.

The original 8-byte empty bodies at 800376a0..800376c8, 8003835c..80038374 and
800395ec..80039604 remain unowned: position alone does not establish main-game
callback names. The six recovered units leave 45 prior shared candidates outside
trial ownership. Next are explosion construction, line trails, projected/world
lines and story/screen sprites; then remaining item/camera engines, full
trial/editor boundaries, main matching drafts, SDK/data, other images and
ordinary-play work.

Trial reaches 214 matching C functions / 81,096 text bytes / 151 C units, plus
398 read-only bytes, one separate 108-byte assembly body and three complete C
drafts. Its 218 reviewed entries are still a partial census. All 152 independent
units occupy 81000000..81014230. Global exact C is 785 image-local functions /
399,836 text bytes / 587 units. Main's 477 C functions and 37 drafts are unchanged.
The complete-game goal remains active.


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


Trial quads/fragments/ambient effects were committed as `57cabdf` (Codex).
Six more units reuse unchanged main C for explosion construction, line-trail
creation/drawing/sampling, projected-quad creation/drawing, world lines and
story/screen sprites. All nine new functions / 2,664 text bytes compile exactly
with actual trial calls, globals and handler-table entries; no additional data
span or nonmatching body is claimed. The two jr-ra/nop bodies at
800330f8..80033108 after SpawnExplosion remain unnamed and unowned.

The existing geometry and model-drawing expectations now accept image bindings
and independently relocated source. Trial geometry passes 1,397 cases/operations:
six allocations, 28 line updates, 72 line draws, 24 projected quads, 648 actor/foot
shadows, 327 world lines, 162 story/screen sprites and 130 carried operations.
The carried sequence creates a line trail and projected quad, samples 60 points,
marks the trail finished, explicitly releases the persistent quad and runs 66
actual DrawEffects ticks. It checks 1,725 line and 65 quad submissions, list/free
slots, handler order, complete owned state, 512-byte scratchpad guards, flame UV
updates and returning ABI. Line count remains capped at 47 while subsequent
writes replace slot 47; drawing only consumes the counted history. Finishing
retains the last draw before removal. Projected quads have no implicit expiry.

Explosion construction adds 348 cases with full-pool selection, retained input
aliases, 96/30-call RNG paths, main-compatible durations and the no-sound mode 2.
The carried sprite sequence now makes fourteen construction calls, including all
three explosion kinds, and checks 2,021 sprite submissions over 112 dispatcher
ticks. All effects finish except the intentionally empty smoke modes until their
existing expiry fixture; no trial smoke motion is invented. The full trial sprite
suite reaches 3,005 cases. Actual pool, transforms, movement, normalization and
sprite wrappers execute; terrain/matrix/projection/final drawing and sound
remain supplied boundaries. This is instruction/state evidence, not ordinary play.

Trial reaches 223 matching C functions / 83,760 text bytes / 157 C units, with
unchanged 398 read-only bytes, one separate 108-byte assembly body and three
complete drafts. Its 227 reviewed references remain a partial census. All 158
independent units occupy 81000000..81014cc0. Global exact C is 794 image-local
functions / 402,500 text bytes / 593 units; main remains 477 C plus 37 drafts.
Thirty-nine prior shared trial candidates remain outside ownership. Continue
shared item selection/notification, item pools/projectile/motion, grapple and
camera engines; then full trial/editor census and logic, main matching drafts,
SDK/data ownership, other images and ordinary-play validation. The full goal
remains active.


All thirteen exact-image comparisons and 34 tool tests pass; all 216 Python files
pass lint/format checks. The affected main regressions and every trial suite pass
with all 158 independent units: engine, actors, I/O, models, audio, graphics,
effects, screen/resources, particles, sprites, weather, surfaces, scene effects,
geometry, AI, routes, perception, combat, actor-update and input. Full source/SDK/
data recovery, remaining images and ordinary-play validation are unfinished.


Trial explosions/geometry/sprite wrappers were committed as `47e5a9c` (Codex).
Twelve further units reuse unchanged main C for inventory counting/search/
selection/refresh, consume/refund, pickup notifications, item TIM preparation,
item reset/allocation/registration/removal, held models, both motion variants and
both drawing rotation orders. All nineteen functions / 4,684 text bytes compile
exactly with actual trial calls/globals and GP. There is no new data ownership.
The two drawing candidates are disambiguated by their verified UpdateModelPart /
UpdateModelPartZYX calls, not code shape alone. The empty 8-byte body at
8003b36c..8003b374 remains unowned and unnamed.

Existing inventory, pool, motion, TIM and notification expectations now accept
image bindings/independent code while retaining the main fixture paths. The new
check_trial_items.py passes 8,882 original/rebuilt/independent cases/operations:
56 counts, 2,304 searches, 1,607 selections, 359 refreshes, 3,072 consume/refunds,
160 pickup requests, 168 notification draws, eighteen TIM palettes, 76 held-model
operations, ninety pool cases, 412 motion cases, 28 draws per rotation order and
504 carried operations. The carried sequence spans eighty steps with twelve
notifications, repeated consumption/refunds/refresh/selection/held-model changes
and 136 sprite submissions, ending after natural notification expiry.

The checks preserve byte inventory wrapping and unchecked indices below 128,
item 0's nonconsumption, refresh's pre-gate inventory read, output aliases,
notification short narrowing/blinking/head-only expiry and retained tail ticks,
30-slot recycling within the 32-slot pool, the allocator's 140-byte clear versus
148-byte slot and the null-collider trap for an exhausted empty list. Both motion
variants retain signed overflow, their distinct no-height behavior, ray/water
transitions and the scaled variant's X-velocity use for splash Z. Real pool,
collision, TIM parsing and scalar SDK rotation execute; terrain/ray results,
water effects, sound and final model/sprite drawing remain supplied boundaries.
These are instruction/state fixtures, not full trial item dispatch or ordinary play.

Trial reaches 242 exact C functions / 88,444 text bytes / 169 C units, with
unchanged 398 read-only bytes, one separate 108-byte assembly body and three
complete drafts. The 246 reviewed references remain a partial census. All 170
independent units occupy 81000000..81015f40. Global exact C is 813 image-local
functions / 407,184 text bytes / 605 units; main remains 477 C and 37 drafts.
Twenty-seven prior shared candidates remain outside trial ownership. Continue
item/projectile construction/control, grapple and camera engines; recover the
trial resource lifecycle/dispatcher and full trial/editor census, then main
matching drafts, SDK/data ownership, other images and ordinary-play validation.
The complete-game goal remains active.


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


Trial inventory/pool/motion/drawing was committed as `b14f702` (Codex).
Five more units reuse unchanged main C for item aiming, shuriken/kunai launches,
grapple construction/state helpers and rope/trail drawing. All nine functions /
3,924 text bytes compile exactly with verified trial calls/globals and GP.
The complete grapple controller at 8003c648..8003cb4c additionally reuses the
existing 1,284-byte nonmatching/game.exe/grapple_control.c draft. Main and trial
retail instruction bodies are identical outside relocated calls/globals; the
draft has the same 22 differing word offsets in both images. It is independently
executed at 810f0000, separate from matching coverage and the exact source pack.
Trial UpdateItems selects table 8007959c; its slot 6 names ControlGrapple 8003c648,
consistent with the launcher's handler assignment. No handler-table data ownership
or complete item-dispatch recovery is claimed here.

Shared aiming, blade and grapple expectations now accept image bindings and
independent source. Existing terrain-cell setup also accepts the target's terrain
context/default probe. Pool fixtures install SDK square-root observation at the
selected image's address. Trial item/effect/global guards overlap, so existing
owned-region merging preserves their full state before initialization. Every independently recovered unit is loaded, and owned buffers retain their
full guards.

check_trial_projectiles.py passes 1,302 original/rebuilt/independent cases/steps:
177 supplied aiming cases, 120 real-terrain-cell traces, 170 grapple launches
(including eleven SDK overflow traps), fifteen helper/state sequences, 98 blade
launches (six SDK traps), 33 consecutive launches, 327 grapple control cases
(one SDK trap), 147 rope/trail cases and 215 carried grapple lifetime steps.
The blade sequence retains thirty active item slots and 33 owned weapon trails:
oldest-item recycling does not automatically remove an orphaned trail. Six
carried grapple sequences include three real launches and reach natural item
removal. These reuse the existing scalar oracles and preserve full owned state,
ABI, callback order, live mutations, source/global overlap and GTE controls.

Aiming retains short count narrowing, sixty-two-step negative-count tracing,
node-boundary skipping, missing-height/cache rules and normalization/division
traps. Grapple launch retains sequential X/Z rotation using the updated X value.
Rope drawing uses near depth for the far endpoint's blue channel; the trail cap
of 64 still permits a write to slot 64 (overlapping the aiming state), without
invented bounds checks. Actual pools/collision, flat terrain and SDK normalization,
cross products, trigonometry, square roots and clamps execute. World points,
projection, final model/line submissions, impact effects and sound remain supplied.
This is instruction/state evidence, not trial captures, pixels or ordinary play.

Trial reaches 251 exact C functions / 92,368 text bytes / 174 C units, with
unchanged 398 read-only bytes, one 108-byte assembly body and four complete
drafts. Its 256 reviewed references remain a partial census. All 175 exact
independent units occupy 81000000..81016eb0, plus the separate controller draft.
Global exact C is 822 image-local functions / 411,108 text bytes / 610 units;
main remains 477 exact C and 37 drafts. Twenty-two prior shared candidates remain
unowned. Next are the trial item resource lifecycle and dispatcher, remaining
projectile/control and camera bodies, full trial/editor census, main matching
drafts, SDK/data ownership, other images and ordinary-play validation.

Read-only inspection identifies trial UpdateItems at 8003abc8..8003b1e4. It starts
with held-item drawing, traverses ItemHandlers 8007959c and ends after aim/camera
handling. It omits the main reset/unlock prefix and map-exploration suffix.
These are next-step boundaries, not source recovery credit. The full goal remains
active.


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


Trial aiming/blade/grapple recovery was committed as `14eefda` (Codex).
The trial item dispatcher now matches 1,564 bytes at 8003abc8..8003b1e4.
It reuses the reviewed main algorithm with the absent reset/unlock prefix and
map-exploration suffix removed; held-model attachment, live list traversal,
camera modes 20/6, aiming, distance/scale/color rules and source operation order
remain intact. The 32-byte teardown at 8003a7dc..8003a7fc is exact, sharing its
ResetItems body with the main translation unit through src/shared/item_free.inc.
Main code bytes and coverage are unchanged.

The complete initializer at 8003a374..8003a7dc is a separately executed C draft.
The ordinary source compiles to the full 1,128 bytes with fourteen differences,
all prologue/epilogue stack offsets: retail uses 0x128 bytes versus C's 0x28.
No dummy pathname buffer or stack-padding workaround is introduced. The loader
uses the game item archive, replaces icons 1/7/8/9 with entries 77/75/74/76,
loads sixteen models, retains the shuriken fallback in unassigned model slots,
and clears four carrier pointers. It does not load campaign map textures or
initialize exploration/reveal state. ColoredRiceModels is at 800ba6f0, after the
four carrier slots at 800ba6e0, rather than adjacent to the 32 model entries.

The TrialItemCarriers identity is established by actual consumers, not adjacency:
8003ea38..8003eab8 assigns CurrentActor for item IDs 1/7/8/9; the HUD at
80039ad0..80039bd0 compares the entries with PlayerActor; 8003e36c..8003e3ec drops
and clears entries owned by an actor using the four IDs at 80079594. These
consumers remain future recovery work. No table/data ownership is claimed.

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

Existing resource and update fixtures now accept image symbols, GP, complete
independent sources and the explicit campaign/trial differences. Regions merge
overlapping target globals while preserving their guards. The independent trial
pack contains all 177 exact source units at 81000000..810174f0; each draft executes
separately at 810f0000 in its respective fixture. The main resource/dispatcher
oracles and returning ABI checks remain in use. Live callbacks can change held
models, list links/handlers, camera state, trace origins and targets; initialization
also checks an already-relocated archive and a model-table mutation during loading.

Trial reaches 253 exact C functions / 93,964 text bytes in 176 C units, with
unchanged 398 read-only bytes, one 108-byte assembly body and five complete drafts.
Its 259 reviewed references remain a partial census. Global exact C is 824
image-local bodies / 412,704 text bytes in 612 units. Main remains 477 exact C
plus 37 complete drafts. Twenty-two prior shared candidates remain unowned.

Next are trial pickup/special-item carrier transitions and grapple targeting,
remaining projectile/camera engines, full trial/editor census and integration,
main matching drafts, SDK/data ownership, other images and ordinary-play work.
The full game remains the active goal; this is not a completed trial item engine.


All thirteen exact-image comparisons and 34 tool tests pass; all 219 Python files
pass lint/format checks. Main resource initialization/teardown, item update/held
models, story-resource lifetimes and complete grapple regressions pass. Every
trial suite passes with the complete 177-unit independent source set: engine,
actors, I/O, models, audio, graphics, effects, screen/resources, particles, sprites,
weather, surfaces, scene effects, geometry, inventory/items, projectiles/grapples,
item resources/update, AI, routes, perception, combat, actor-update and input.
Full source/SDK/data recovery, remaining images and ordinary-play validation
remain unfinished.


Trial item resources/dispatch was committed as `5c65cd1` (Codex).
Seven further trial functions now match 2,912 text bytes in three C units:
PlaceItemPickup 8003e158/532, DropActorTrialItems 8003e36c/128,
DropHeldActorItem 8003e3ec/536, ControlThrownPickup 8003e604/276,
ControlItemPickup 8003e718/1204, ControlFallingPickup 8003ebcc/228 and
ControlNoopItem 8003b36c/8. The actual ItemHandlers entries 24/25/26/28 verify
the controller identities. The generic empty handler is now named from its
verified dispatch use, not merely its proximity to the allocator.

The main drop/flight/falling bodies are shared through three .inc files;
main source counts and all bytes remain unchanged. Trial placement additionally
records four VECTOR origins at 800ba0f8; the drop wrapper uses the four short
IDs at 80079594 and clears matching carrier slots after each real drop call.
The common placement argument is refined to int: retail compares the incoming
32-bit value in the trial switch while narrowing slot/flag stores. High-word
aliases such as 65537 therefore store item 1 without recording item 1's origin.
Every main caller still compiles identically with the refined declaration.
include/trial_item.h holds these verified trial-specific declarations and is also
used by the existing initializer draft. No new initialized-data ownership is claimed.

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

The pickup checker reuses the existing pool/constructor and controller oracles,
parameterized for image bindings and campaign/trial rules. Its counts are 205
construction cases, 94 create/recycle/release operations, 404 control cases,
eighteen refresh cases, 253 special-item/alias/mutation cases, 87 carrier-drop
cases and 103 carried-dispatch operations. All combinations of four carrier slots are
exercised across empty/player/other owners, plus alternate owner and live table/
carrier mutations. The existing independent-source helper now accepts an aligned
start address within the same bounded arena so both images' full source sets
coexist: trial at 81000000..81018060 and its data module at 81018060..8101d5f0.
No source filtering or duplicate raw-input test framework is introduced.

Trial reaches 260 exact C functions / 96,876 text bytes / 179 C units, with
unchanged 398 read-only bytes, one 108-byte assembly body and five complete drafts.
The 266 reviewed references remain a partial census. Global exact C is 831
image-local bodies / 415,616 text bytes / 615 C units. Main remains 477 exact C
plus 37 drafts. No draft is moved into exact coverage by the runtime checks.

Next are trial grapple targeting and remaining blade/projectile/camera engines,
special-item HUD/mission integration, full trial/editor census, main matching
drafts, SDK/data ownership, other images and ordinary-play validation. Twenty-two
prior shared candidates remain unowned. The full goal remains active.


Next-step retail inspection: TraceGrappleAim is 940 bytes at 8003ecb0..8003f05c.
Besides relocated calls/globals and internal jumps, it differs from the main
8005bed0 body at +0x2dc: the final accepted-target material rejection mask is
0x300 rather than 0xf00. The earlier missing-height check still uses 0xf00.
Its scratch result is 800b9fa8. Reuse requires preserving this trial-specific
mask; these observations do not add source or matching coverage.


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


## Exact shared grapple targeting (2026-11-24)

The pickup increment was committed as `2d858b5` (Codex). TraceGrappleAim now
matches all 940 bytes in GAME.EXE at 8005bed0 and TRIAL.EXE at 8003ecb0.
The former main draft is removed; src/shared/grapple_aim_trace.inc holds the
common readable algorithm with image wrappers declaring the final material mask.
An early vertical-only return, the explicit trace-step retry branch and assigning
material history after the position advance reproduce the retail control flow
and scheduling under the unchanged compiler profile. No register pins, padding,
assembly substitutions or compiler exceptions are added.

The trial final gate masks 0x300 rather than the main's 0xf00. Both missing-height
retry gates still use 0xf00. Trial result storage is bound to 800b9fa8. Normalized
negative counts remain 46, postdecrement traversal retains its extra query,
attachment Y is cached, result padding is copied and signed arithmetic/traps,
material-transition restrictions, slope widths and strict height limits remain.

The existing grapple checker now accepts image bindings/GP and complete independent
source packs. Each image passes 477 supplied-height cases with a scalar oracle,
640 real-cell cases and 960 carried dispatcher ticks: 2,077 cases/operations.
All sixteen material classes, missing-height retries, material/slope transitions,
count/normalization limits, aliases and callback mutation timing are checked.
The dispatcher sequences run both traces and the real height query over a ledge,
checking the exact anchor (384, -470, 0), attachment-height boundary, behind-actor
rejection, selected item, reticle feedback and camera modes 20/6/0. Complete
owned buffers/guards, terrain queries, square-root inputs, events and returning
ABI agree. Posed attachment points and final sprite submission are supplied.
These fixtures are not ordinary-play, GPU-pixel or complete-game evidence.

The main integration independently links both traces, UpdateItems and
GetTerrainHeight. Trial executes all 181 exact executable units independently;
its projectile suite now passes 3,379 cases/operations, including the unchanged
nonmatching grapple controller. The pickup suite passes all 1,164 cases/operations
with all 219 executable/AI-module units together. Main item aiming (177+120),
item update (542+18), trial resource/update (456) and trial engine (1,905)
regressions pass. All thirteen images remain exact; 34 tool tests and 220-file
Python formatting/lint checks pass.

Main reaches 478 exact C bodies / 272,388 text bytes / 358 C units, with 36 drafts
and six separate assembly bodies among its 520 reviewed game boundaries.
Trial reaches 261 exact C bodies / 97,816 text bytes / 180 C units; its partial
census is 267 reviewed entries including one assembly body and five drafts.
Global exact C is 833 image-local bodies / 417,496 text bytes / 617 C units.
Read-only/small-data/data and assembly coverage are unchanged.

Next are the remaining grapple/controller matching differences and trial blade,
caltrop/projectile and camera engines, special-item HUD/mission integration,
full SDK/data and indirect-call audits, trial/editor census, other executables
and ordinary-play validation. The prior 22 shared candidates remain unowned.
The full multi-image goal remains active.


## Exact shared grapple controller (2026-11-24)

Grapple targeting was committed as `f452380` (Codex). ControlGrapple now matches
all 1,284 bytes in main (80054810) and trial (8003c648). The reviewed body moves
from nonmatching/game.exe to src/game.exe and is compiled unchanged for both
images. The flight branch explicitly caches GrappleTicks in the ordinary counter
also used by the mutually exclusive rope-smoothing branch. This resolves both
remaining temporary/register regions under the normal compiler profile. No
register pins, barriers, padding or assembly replacements are introduced.
The retail item tables independently confirm handler 6 in both images.

The source retains flying, anchoring, pulling and removal, the two normalization
calls, blend/advance order, callback-visible countdown updates, trail-limit
behavior and final pool unlink. Existing main checks pass 327 controller cases
(including one SDK normalization trap), 147 rope cases and 215 carried lifetime
steps. The trial projectile suite passes all 3,379 cases/operations with the
controller in its complete 182-unit independent source pack. The separate draft
loader/redirect is removed from both trial projectile and item-update fixtures.
Trial resource/update checks pass 456 operations, including 227 actual-dispatch
grapple steps; pickups pass 1,164 operations with all 220 executable/module units.
World points, projection, final rendering, impact particles and sound remain
supplied boundaries. No ordinary-play or GPU-pixel validation is claimed.

All thirteen exact-image builds, 34 tool tests and 220-file Python formatting/
lint checks pass. Main reaches 479 exact C functions / 273,672 text bytes / 359
C units, plus six separate assembly bodies and 35 drafts among 520 reviewed
boundaries. Trial reaches 262 exact C functions / 99,100 text bytes / 181 C units,
plus one assembly body and four drafts among 267 reviewed boundaries. Global
exact C is 835 image-local bodies / 420,064 text bytes / 619 C units. Data and
assembly coverage are unchanged.

Next are trial blade/caltrop/projectile and camera engines, the remaining main
matching drafts, special-item HUD/mission integration, full SDK/data/indirect-call
audits, trial/editor census, the other executables and ordinary-play validation.
The prior 22 shared candidates remain unowned. The full goal remains active.


## Trial blade controllers and dispatch (2026-11-24)

The shared grapple controller was committed as `a1c8745` (Codex). Trial
ControlShuriken at 8003b5a8 / 1,524 bytes and ControlKunai at 8003bda4 / 1,176
bytes now have reviewed inventory entries, symbol bindings and independent
execution of the existing main C drafts. Retail handler entries 0/1 and complete
main/trial instruction comparisons establish their identities. Fixed instructions
and field offsets agree; only calls, globals and internal jump addresses relocate.

Both drafts emit the original text lengths. Their only mismatches remain stack
offsets: shuriken reserves 152 rather than 160 bytes; kunai reserves 120 rather
than 128. The unused retail interval at SP+0x60..0x67 follows the two projection
vectors. The Ghidra array extent is inferred from this gap and does not establish
a third vector. No unused object or padding is added. These bodies remain drafts
and do not change exact C coverage.

The shared blade fixture accepts image symbols, GP and independently linked
source packs. This also repairs the inherited collision oracle's stale symbol
map. The poison-dart combined launch/flight fixture supplies both symbol sets;
teleport imports its player address from the defining fixture. Main defaults and
the existing private-record replay interface remain intact.

The new trial suite passes 462 cases (including one SDK normalization trap),
twelve carried controller steps and fourteen real UpdateItems ticks, with all
220 exact executable/AI-module units and both separate drafts independently
linked. Actual collision iteration, trail ring writes, pool removal and module
alert publication execute. Shuriken landing transfers to pickup handler 24 and
keeps item ownership; kunai landing removes the item and two empty ticks verify
its retirement. The sequence stops at the shuriken handoff; later collection is
covered separately by the pickup suite. Full guarded state, callback order,
normalization inputs and returning ABI are checked. Motion outcomes, projection,
final drawing, impact particles and sound are supplied for the owned cases.

The existing private main-game projectile CPU records pass through both images:
785 shuriken and 815 kunai records per image, executing actual scaled motion and
terrain queries against the verified local disc resources. This is reuse of
instruction-oracle records, not a new trial capture or ordinary-play evidence.
Main blade cases/steps also pass; caltrop, mine, poison-dart and teleport
regressions pass after the shared fixture changes. All thirteen exact-image
checks, 34 tool tests and 221-file Python lint/format checks pass.

Trial's partial census is now 269 reviewed bodies: 262 exact C, one assembly and
six complete drafts. Main remains 479 exact C / 35 drafts / six assembly bodies.
Global exact C remains 835 image-local bodies / 420,064 text bytes / 619 units.
Next are trial caltrop/projectile and camera engines, remaining main matching
drafts, special-item integration, SDK/data/indirect-call audits, complete image
inventories and ordinary-play validation. The full goal remains active.


## Trial caltrop scattering and lifetime (2026-11-24)

Trial blade verification was committed as `283d787` (Codex). ControlCaltrops at
8003d208 now reuses all 344 exact bytes of src/game.exe/caltrop_control.c.
Trial handler entry 2 confirms the identity; fourteen retail word differences
from main are calls, globals or internal jump relocations. SpawnActorCaltrops
at 8003cebc / 844 bytes likewise differs from main in fifteen relocated words,
with actor call sites at 80025834 and 800296a8. It reuses the complete existing
main draft, whose 836-byte output still forwards the random speed instead of
performing retail's store/reload. No new compiler exception or workaround is
introduced; scattering remains outside exact coverage.

The caltrop fixture now resolves image symbols/GP and independently linked source.
Its collision oracle accepts an explicit model part, allowing all four spawned
items to be checked together without replacing the real list/handler dispatch.
The shared scalar source still caches horizontal camera direction, resamples
actor action/model/position for each item, preserves the two hand-spread paths,
double hand offset, normalization traps, yaw-based fallback, four RNG advances,
signed products, collision sizes/flags and fourth-payload return.

The trial suite passes 67 scatter cases (two SDK traps), 87 control cases and
thirteen carried steps, plus six multi-item sequences with twelve four-item
scatters and 51 actual dispatcher ticks: 230 cases/operations. All 183 exact
executable units and 38 AI-module units are independently linked; scattering is
one separate draft. The carried sequences cover the three action modes, flight,
landing, persistent settled drawing, body-contact or missing-floor removal,
empty ticks and reuse of all four returned slots. Settled items skip motion
even when the supplied motion outcome is negative. Sound occurs before owner
clears; live callbacks, continued contact iteration, full owned bytes/guards,
RNG and returning ABI agree across retail, rebuilt and independent source.
Owned-case motion and posed attachment replies, drawing, water effects and
sound remain supplied boundaries.

All 1,000 existing main-game JP caltrop records also pass through both main and
trial, checking four-item construction, final RNG and controller output/cues
with actual terrain/motion. These are reused CPU instruction records, not
ordinary-play captures. Main pickups/refresh and blade controls pass after the
collision-oracle change; trial pickups pass 1,164 operations, blades pass 488,
and projectiles/grapples pass 3,379 using the expanded independent source packs.
All thirteen exact-image checks, 34 tool tests and 222-file Python lint/format
checks pass.

Trial reaches 263 exact C functions / 99,444 text bytes / 182 C units. Its partial
census is 271 reviewed bodies: 263 C, one assembly and seven complete drafts.
Main remains 479 exact C functions and 35 drafts. Global exact C is now 836
image-local bodies / 420,408 text bytes / 620 C units. Assembly/data coverage is
unchanged. Twenty-one prior shared candidates remain unowned. Next are colored
rice and remaining projectile/camera engines, main matching gaps, special-item
integration, full SDK/data/indirect-call and image inventories, and ordinary-play
validation. The complete multi-image goal remains active.


## Trial colored-rice reservations and collection (2026-11-24)

Caltrop recovery was committed as `7864d8a` (Codex). PlaceActorColoredRice at
8003d360 / 596 bytes and ControlColoredRice at 8003d5b4 / 624 bytes now reuse
src/game.exe/item_colored_rice.c unchanged. Both complete bodies match the normal
trial compiler profile. The actor call at 800294d4 and retail handler entry 8
establish their use. Sixteen placement and 31 controller word differences from
main are fully accounted for by relocated calls/globals/internal jumps.
Trial ColoredRiceModels at 800ba6f0 is distinct from ItemModels at 800ba660;
the main-image table alias is not carried into the trial fixture.

The shared checker now uses image bindings/GP and independent source packs,
prepares merged guarded target regions and supplies its own terrain boundary
instead of inheriting main-only mine addresses. Its scalar controller accepts
an item slot for actual multi-item dispatch. Existing main and poisoned-rice
fixture interfaces remain supported. Placement keeps both five-color scans,
callback-time changes, facing offset, wrapped refunds, and unowned collision
creation. Control retains draw-after-water-removal, color-model selection,
owner/status/action gates and inventory/notification/refresh order.

The trial suite passes 291 placement cases, 555 control cases and twelve carried
steps, plus a twenty-operation sequence with ten placement attempts, eight real
dispatcher ticks and two resets: 878 cases/operations. Five reservations prevent
a sixth allocation. A status-blocked owner releases a color while its item stays
live; placing another item reuses that color, and collecting the older item then
clears the replacement's reservation. Water removes the remaining items but keeps
drawing and leaves all five reservations stale, preventing further placement
until reset. Reset permits placement again; final empty dispatch is verified.
Full owned state/guards, callback order and returning ABI agree across retail,
rebuilt and independently linked source. Real pool/collision ownership, iterator,
notifications, selection refresh and SDK trig/movement execute. Owned terrain and
attachment replies, final drawing, actor action/selection and sound are supplied.

All 1,200 existing main-game JP marker instruction records pass through both
main and trial, checking placement and valid-marker updates with actual terrain,
complete guarded state, callback order and unchanged resources. These are reused
CPU records, not ordinary-play captures or rendered-marker evidence. Main
colored-rice and poisoned-rice regressions pass. Trial caltrops (230), pickups
(1,164), blades (488) and projectiles/grapples (3,379) pass with the expanded
source packs: 184 exact executable units, or 222 with the AI module. All thirteen
image comparisons, 34 tool tests and 223-file Python lint/format checks pass.

Trial reaches 265 exact C functions / 100,664 text bytes / 183 C units, with one
separate assembly body and seven drafts in its 273-entry partial inventory.
Global exact C is 838 image-local bodies / 421,628 text bytes / 621 C units.
Main remains 479 exact C bodies and 35 drafts; assembly/data coverage is unchanged.
Twenty prior shared candidates remain unowned. Next are the remaining trial
projectile/trap and camera engines, main matching gaps, special-item integration,
full SDK/data/indirect-call and image inventories, and ordinary-play validation.
The complete multi-image goal remains active.

## Trial arrow variants, embedding and dispatcher lifetimes (2026-11-24)

Colored-rice recovery was committed as `43aade1` (Codex). Trial now owns the
contiguous 2,052-byte arrow span at 8003f05c..8003f860: SpawnPoisonArrow and
SpawnNonWeaponArrow (68 bytes each), SpawnArrow (808), ControlArrow (1,020) and
ControlEmbeddedArrow (88). Four C units reuse the main variants/controller/
embedded bodies and a shared constructor with a real image-specific branch.
Both main and trial compile exactly under their unchanged compiler profiles.

Trial construction omits both comparisons against the minimum signed distance
value used to select main-game fire arrows. Trial always initially selects item
22, handler 16 and collision flags 0x5056; negative-distance compensation, mutable
distance/RNG, square-root/division and unowned collision geometry remain shared.
Main retains separate pre-registration and post-collision sentinel reads, so live
changes between them remain visible. The two flag-replacement wrappers still
read the returned object's current collision index. Actor/trap calls at 80029f60
and 8004405c, wrapper calls at 8003f064/8003f0a8 and handler slots 16/17 establish
the trial relationships. No direct caller or stored pointer to either variant
wrapper was found in the trial executable/three overlays; this does not prove
them unreachable, and the full indirect-call inventory remains open.

The two wrapper bodies differ from main in four relocated words, the controller
in 31 and the embedded callback in two. Trial TransposeMatrix at 80062930 is
identical across its 64-byte body. GsMulCoord2 at 80065340 matches all 752 bytes
apart from two relocated internal calls at +0x1c/+0x28, to +0x80/+0x1e0. These
SDK anchors are observed/executed by the bounded math fixture, not claimed as
new recovered source.

The generalized arrow checker now uses image bindings/GP and complete relocated
source packs instead of inheriting main-only fire/explosive addresses. It retains
the independent scalar launch/control/lifetime oracle, owned guarded regions,
mutation points, SDK fault state and returning ABI checks. The trial suite links
188 exact executable units (187 C plus one assembly) and 38 AI-module C units.
It passes 42 launches, 111 controls and nine embedded updates with eight SDK
traps; 532 carried/recycling steps and sixty variant cases; and three further
carried launches with 502 actual UpdateItems ticks. These 1,259 cases/operations
cover ground embedding, body attachment and stopped-flight handoff, followed by
natural postincrement expiry, draw after removal and empty dispatch. Distinct
stale stack values do not escape the overwritten composition translation.
Pool/collision ownership, iteration, SDK normalization/transpose/composition,
clamping and RNG execute. Owned motion outcomes, final drawing/impact/audio
remain supplied boundaries.

All 1,013 existing main-game JP arrow records pass through both images with real
terrain and scaled motion. Launch state/RNG, recorded control state/cues/collider,
complete guarded state/events and unchanged terrain agree. The recorded disable
boundary retains the old collision index; a separate pass uses the actual helper
and compares original/rebuilt/independent behavior. The records contain no fire
sentinel inputs; owned cases explicitly check that main/trial difference. These
are reused instruction records, not trial ordinary-play captures.

Main arrow regression passes 754 cases/steps and the same 1,013 records. Main
spear regression, which imports arrow preparation/variant helpers, passes 326
cases/steps (three SDK traps), all 300 saved records and 120 terrain lifetime
steps. Its nine previously documented capture-boundary cue differences remain
reported. All thirteen image comparisons, 34 tool tests and 224-file Python
lint/format checks pass.

Trial reaches 270 exact C functions / 102,716 text bytes / 187 C units, with one
separate assembly body and seven drafts in its 278-entry partial inventory.
Global exact C is 843 image-local bodies / 423,680 text bytes / 625 C units.
Main remains 479 exact C bodies and 35 drafts; assembly/data coverage is unchanged.
Seventeen prior shared candidates remain unowned. Next are trial spear traps,
status clouds, gun projectiles and camera engines, remaining main matching gaps,
full SDK/data/indirect-call and image inventories, and ordinary-play validation.
The complete multi-image goal remains active.

## Trial spear traps, status clouds and gun impacts (2026-11-24)

Arrow recovery was committed as `6296d33` (Codex). Nine further trial functions
now reuse five complete main-game C units: spear_variant.c, spear_trap.c,
status_cloud.c, gun_launch.c and gun_control.c. Their contiguous 2,880-byte span
is 8003f860..800403a0. All bodies match the unchanged compiler profile; no source
padding, instruction substitutions or assembly expansion is introduced. Direct
retail comparisons differ in two, 23, seventeen, thirteen and eleven words per
unit, respectively, all verified relocated calls/globals/internal jumps.

Spear construction is called by the map trap at 80044134 and poison wrapper at
8003f868. The smoke wrapper is called at 800441d4; actor spit at 80028ab8 and both
cloud wrappers call the shared spit constructor. Actor gun fire calls 8003ff88
at 8002a04c. Retail item-handler slots 18/20/22 name the three controllers.
Trial gun control calls SetActorAlertPosition in the AI module at 800ce10c,
instead of the main executable's helper. No direct call or stored pointer to
SpawnPoisonSpearTrap or SpawnPoisonCloud was found across the trial executable
and its three overlays. Their behavior and complete extents are verified, but
their ordinary use and the full indirect-call census remain unresolved.

The main spear/cloud/gun checkers now accept target bindings/GP and independent
source packs. Spears and guns use the generic arrow/flight machinery; cloud
ownership uses the generic item fixture. Gun distance, scratch trace positions,
terrain observations and unconditional cause-one alert state use target bindings.
Real SDK calls, overflow/traps, input aliases and callback mutation order remain
checked. The main terrain-trigger fixture explicitly selects the main arrow/
cloud symbols and fire-sentinel policy when invoking the shared launch oracles;
its real projectile sequences remain supported after this generalization.

The new check_trial_traps.py links all 193 executable units (192 C and one
assembly) plus 38 AI-module C units independently and verifies the retail handler
table before execution. It passes 2,019 owned cases/operations:

- Spears: 28 launches, 151 controls, 117 lifetime/recycling steps, thirty poison
  variants, then twelve carried launches and 504 real dispatcher ticks. Three
  normalization traps agree. Six ordinary/poison/contact scenarios each execute
  two full lifetimes with slot reuse and empty ticks. Negative/zero/positive
  motion results are ignored, reversal occurs at age 35, and expiry at age 40
  still draws and checks collisions afterward.
- Clouds: 58 launches, 223 controls and 348 lifetime/recycling steps, then six
  carried launches and 166 dispatcher ticks. Two cycles create smoke, poison and
  spit together, emit their respective variants, grow colliders during ages
  33..64, retain the final extent, retire all three at 81 and reuse their slots.
  Signed age overflow and post-emission age/index changes remain in owned cases.
- Guns: 82 launches, 133 controls and 65 lifetime/recycling steps, then sixteen
  carried launches and eighty dispatcher ticks. Fifteen normalization traps agree.
  Target/no-target, hit/miss and contact/no-contact combinations each execute two
  complete shots and empty ticks. Contact resolution waits two updates; miss
  effects and half-duration AI-module alerts precede actual collision/item removal.

Full owned state/guards, callback history and returning ABI agree across retail,
rebuilt and independently linked C. Pool/collision ownership, collision iteration,
SDK normalization/distance and the actual trial AI alert helper execute. Owned
motion/traces, posed attachments and final drawing/effects/audio remain supplied.

Existing main JP records pass both images: 300 spears plus 120 real-terrain
lifetime steps, 24 cloud lifetimes / 1,944 updates, and 544 gun shots with real
targeted/free terrain traversal and height queries. The nine known spear
capture-boundary cue differences are explicitly checked: the recorder retains
the disabled collider index, whereas the actual helper clears it. Original/
rebuilt/independent state/events agree within each boundary. Terrain remains
unchanged. No new trial capture, rendered output or ordinary-play proof is claimed.

Main spear/cloud/gun regressions pass, together with 638 main terrain-trigger
cases, thirty real projectile/retrigger sequences and all 5,000 saved surface
records. Trial arrows pass 1,259 cases/operations and 1,013 saved records with the
expanded 231-unit source pack. All thirteen exact image comparisons, 34 tool
tests and 225-file Python lint/format checks pass.

Trial now has 279 exact C functions / 105,596 text bytes / 192 C units, one
separate assembly body and seven drafts in its 287-entry partial inventory.
Global exact C is 852 image-local bodies / 426,560 text bytes / 630 C units.
Main remains 479 exact C bodies and 35 drafts; assembly/data coverage is unchanged.
Twelve prior shared candidates remain unowned. Next are trial camera terrain,
smoothing, clipping/stealth and initialization, map-object/mission engines,
remaining main matching gaps, full SDK/data/indirect-call and image inventories,
and ordinary-play validation. The complete multi-image goal remains active.


## Trial shared camera engines (2026-11-24)

Spear/cloud/gun recovery was committed as `6b9f64a` (Codex). Seven trial camera
functions now reuse five unchanged, readable main-game C units: camera_terrain.c,
camera_smoothing.c, camera_clip.c, camera_stealth.c and camera_init.c. Their 4,636
text bytes and the wall-push table's 64 initializer bytes match under the pinned,
unchanged compiler profile. Complete retail comparisons differ in 37, 41, 27,
22 and eleven words per unit, all verified relocated calls/globals/internal jumps.

The reviewed trial entries are GetActorTerrainPitch at 80040668 (304 bytes),
PushCameraFromWalls at 80040798 (1,164), SmoothCameraVector at 80040ea4 (512),
MakeCameraDifference at 800410a4 (676), ClipCameraRay at 80041864 (1,320),
SelectStealthCamera at 80042700 (480), and InitCamera at 80043664 (180).
The local push table is 80012a98; look/eye smoothing records are 8007a0f4/8007a104,
and stealth poses are 80079c24. The latter records/table remain original data.
Trial calls establish pitch in endpoint construction, push in placement and
first-person logic, clipping in placement/stealth search, selection in UpdateCamera,
and nine initialization sites. Names remain descriptive T2 identities, not debug
symbols transferred from T1.

The five main instruction fixtures now accept target bindings/GP and independent
source packs. Original and relocated entries retain the same observation/trap
sites; scalar expectations use the target's actual math, state and RNG. The new
check_trial_camera.py executes all 198 exact executable units independently and
passes 3,151 owned cases/operations:

- 72 pitch and 267 wall-push cases, retaining missing-height/delta gates, signed
  limits, cache resets, all masks, corner thresholds, aliases and live reads.
- 416 actual-math vectors, 283 supplied-math boundaries, three explicit division
  overflow traps and 232 mode/alias cases. A further 144 carried ticks feed
  differences back into both source vectors across nine mode/action/snap phases,
  retaining acceleration histories and temporary smoothing changes.
- 790 clipping cases, including ceiling iteration limits, live mode/sequence
  reads, missing surfaces, narrowed coordinates, ray fractions and aliases.
- 832 stealth cases covering both RNG coins, all starting rows, preferred search,
  exhaustive/fallback paths, signed character/action inputs and mutations.
- 112 initialization cases covering null/actor owners, all overlapping view-copy
  inputs, actual color-table restoration and live changes around the update call.

Full owned state/guards, callback ordering, arithmetic traps and returning ABI
agree across original/rebuilt/independent C. Geometry/SDK math, trial RNG and the
original color-restoration body execute. Owned terrain and placement replies,
plus the initialization update callback, remain supplied boundaries.

The same new checker also regresses all five independently linked main camera
units together against the existing 5,520 JP camera records. Actual terrain and
SDK math execute: 343 pitch, 4,214 push, 1,756 smooth, 1,601 difference, 2,369 clip
and 139 stealth-selection calls are observed. All saved states, complete guarded
memory, callback ordering, returning ABI and immutable map resources agree.
All 2,000 existing JP SDK view-matrix records pass too. World roots, underwater
presentation and final view submission retain the recorder's supplied boundaries.
These main regression records are not new trial captures or ordinary-play proof.

All five main owned suites pass. Required check-all passes all thirteen image
comparisons; test passes 34 tool tests and 226-file Python lint/format checks.
Trial reaches 286 exact C functions / 110,232 text bytes / 197 C units, plus 462
read-only bytes, one separate assembly body and seven drafts in its 294-entry
partial inventory. Global exact C reaches 859 image-local bodies / 431,196 text
bytes / 635 C units. Main remains 479 exact C bodies and 35 drafts; assembly and
initialized-data ownership are unchanged.

Seven prior shared-unit candidates remain unowned. Trial endpoint, placement,
first-person and complete camera-dispatcher recovery remains open; the dispatcher
is 3,460 bytes versus main's 3,916, so sharing its main draft requires a separate
variant review. Next are those camera boundaries, map-object/mission engines,
remaining main matching gaps, full SDK/data/indirect-call and image inventories,
and ordinary-play validation. The complete multi-image goal remains active.


## Trial camera endpoints, placement and dispatcher variants (2026-11-24)

The seven shared exact camera helpers were committed as `1782d77` (Codex).
The remaining four trial camera boundaries now have complete reviewed C:
TransformCameraEndpoints 80041348/1308, SolveCameraPlacement 80041d8c/748,
MakeFirstPersonCameraDifference 80042124/1500, and UpdateCamera 800428e0/3460.
They remain nonmatching; no text/data bytes are added to exact coverage.

The first three reuse their complete main-game drafts unchanged. Direct retail
comparisons have 45, 27 and 46 relocated words respectively. Trial compilation
reproduces every non-stack instruction: 33 endpoint, eight placement and 71
first-person stack instructions differ because each draft frame is sixteen bytes
shorter. Trial's caller chain, original terrain/SDK targets, scratchpad addresses,
stealth-origin table and three eye-history arrays are verified independently.

The complete dispatcher uses src/shared/camera_update.inc with separate main/
trial wrappers. Main behavior and its entire compiled candidate remain unchanged.
Trial differs in three early modes:

- Reverse mode 21 reaches view application without initializing the local
  difference vector. This reads retained stack words; no zero initialization is
  introduced. The frame mismatch can change actual camera coordinates here.
- Freeze mode 22 selects a view only on entry. It restores colors, sets snap,
  clears the camera actor's target, temporarily enters stealth mode, requests an
  unpreferred view, restores mode 22, submits it and publishes the last mode.
  Later frozen updates use zero differences and retain final terrain/color work.
- Death mode 16 uses pose 14's first variant for actor kinds 0x10/0x11 and pose 16
  with the drawn-weapon variant for other kinds. It omits campaign death zoom,
  orbit and roll growth; surrounding death-state setup remains present.

The trial candidate compiles to all 3,460 text bytes and its two SVECTOR literals
match sixteen small-data bytes at 80083e28. The literals remain outside owned
data coverage while the body is nonmatching. Its differences are exactly the
same fourteen frame/save operations and seven reflection-register choices as
the 3,916-byte main draft. Shared pose/stealth-origin/smoothing table contents are
identical across the two images; trial changes come from its code paths.

The camera replay adapter now maps the held action, eye history, terrain trace
storage and complete camera state through target bindings. It rejects treating
main recorded outputs as trial expectations. The new check_trial_camera_drafts.py
runs 368 owned variant cases with original/rebuilt/all exact source helpers:
72 death cases, 288 freeze cases and eight seeded reverse-stack cases. The trial
C dispatcher also passes the 360 initialized death/freeze cases. Its strict
reverse diagnostic exposes different coordinates from the shorter frame; that
path is explicitly unresolved and is not counted as a candidate pass.

All 5,520 existing main-camera input records pass original/rebuilt/independent
trial execution with all 198 exact executable units, actual MCD terrain and SDK
math. Trial exercises pitch 343, wall push 4,284, smoothing 1,756, difference
1,536, clipping 2,956, selection 274, endpoint construction 3,230, placement 1,810,
first-person view 2,782 and dispatcher 5,520 times. The endpoint and first-person
drafts also pass together, with retained stack writes, complete guarded state,
ordered callbacks, returning ABI and immutable terrain checks. World roots,
underwater presentation and final view submission retain supplied recorder
boundaries. These are reused main inputs, not trial play recordings.

The original main regression still passes all 5,520 recorded camera outputs and
2,000 SDK view matrices after adapting the shared replay code. Trial's partial
inventory reaches 298 reviewed boundaries: 286 exact C, one assembly and eleven
complete drafts. Global exact C remains 859 image-local bodies / 431,196 bytes /
635 units. Main retains 479 exact C bodies and 35 drafts. Remaining frame/layout
matches, map/mission engines, full inventories/SDK/data recovery and ordinary-play
validation remain open; the complete multi-image goal stays active.

Separate placement/update diagnostics cover all 5,520 records and exit with a
strict failure report: placement differs in 2,205 records and the dispatcher in
148, with no record overlap. Every difference is the fourth VECTOR word at
800b878c and the corresponding ray-callback payload. Camera fields and all call/
entry counts agree in that corpus; a strict owned reverse diagnostic exposes the
additional coordinate mismatch from its unwritten local words. Sixty-five of
the recorded inputs reach trial reverse mode, but their retained contents happen
to agree, so those records do not replace the seeded edge cases. No padding
comparison is removed and no stack reset is inserted between private records.

The camera/math block 80040668..80043718 now has fifteen contiguous reviewed
entries / 12,464 bytes with no gaps or overlaps: eleven exact C bodies / 5,448
bytes and four drafts / 7,016 bytes. This does not close the trial image census.
Required check-all passes all thirteen images; test passes 34 tool tests and
227-file Python lint/format checks. No generated reports, RAM, assets or records
are committed. Next identified engine spans include map-object action lookup
(80043c58), collision removal (80047b38), screen culling (800481dc) and mission
loading (8004c12c), alongside the remaining matching/layout and whole-image audits.


## Trial map helpers and mission-loading graphics (2026-11-24)

The complete camera drafts were committed as `d23aa55` (Codex). Five further
trial engine functions now reuse unchanged, readable main C with verified target
bindings and the pinned compiler profile:

- FindMapObjectAction, 80043c58 / 168 bytes.
- UnregisterMapObjectCollision, 80047b38 / 80 bytes.
- IsMapObjectOnScreen, 800481dc / 276 bytes.
- ShowMissionLoading, 8004c12c / 996 bytes.
- GetMapVectorLength, 80051b20 / 208 bytes.

All 1,728 text bytes match. Complete main/trial comparisons differ in 6/3/2/19/3
words respectively, entirely relocated globals, calls or internal jumps. The
map-length caller at 80051d58 distinguishes it from the identical camera copy at
80040cd0. Trial object contact and static/dynamic drawing callers verify the
remaining helper roles. Eighteen executable loading calls include self-recursion;
two further calls in trial/menulay.bin request steps seven/eight. That overlay's
larger implementation is not recovered by owning this shared executable helper.

The new check_trial_map_helpers.py links all 203 exact executable units
independently and passes original/rebuilt/source comparisons:

- 225 action lookups: argument/count narrowing, first duplicate, absent rows,
  and negative-count return zero.
- 57 screen cases: inclusive signed XY limits, ignored projected depth,
  full scratchpad/retained padding, real matrix/SDK register transport, and live
  screen-limit mutation. RTPS result arithmetic is supplied.
- 386 removal cases: 384 repeated cases / 768 calls plus two live mutation
  cases. Signed negative and wrapped indices, count limits, sentinel -1 versus
  other negatives, all exercised collider slots, exact removed flags and
  idempotence agree. Actual SetModelPartCollision executes; owned callback changes
  expose the helper's already-selected object pointer and current slot reads.
- 345 vector inputs at each of the two length entries, retaining signed abs
  overflow, arithmetic rescaling and wrapped square accumulation. SDK square root
  executes with the existing bounded leading-zero register hook.
- 730 owned loading cases plus two original-disc KUJI.TIM lifecycles, covering
  both drawing pages, every 16-bit color word in both modes, recursion/cache reuse,
  live descriptor/row/page/cache changes, unknown/interior frees and repeated
  cleanup. Three missing images stop at the unchecked parser argument; widths
  above sixteen remain an unexecuted stack-overwrite boundary.

The loading cases observe 1,022 entries, twelve file requests, 977 TIM parses,
13,991 uploads, 974 synchronizations and 37 frees per build. Full guarded state,
row-buffer padding, ordered callbacks and returning ABI agree. Actual trial TIM
parsing and allocator free execute. File acquisition and GPU upload/sync remain
supplied. The asset, path and cache retain original data ownership; no game bytes
or generated outputs are committed. These are CPU/asset fixtures, not rendered
output, trial recordings or ordinary-play proof.

Shared main regressions pass 732 loading cases, 57 screen / 574 ambient-sound cases
and 765 object-contact / 225 lookup cases. Required check-all passes all thirteen
images; test passes 34 tool tests and 228-file Python lint/format checks.

Trial reaches 291 exact C functions / 111,960 text bytes in 202 C units, plus 462
read-only bytes and the separate 108-byte assembly body. Its partial inventory
has 303 reviewed entries: 291 C, one assembly and eleven drafts. Global exact C
reaches 864 image-local functions / 432,924 text bytes in 640 C units. Main remains
479 exact C bodies with 35 drafts; other image, data and assembly totals are
unchanged. The earlier shared-unit search leaves only executable handoff and
fatal-error wrappers unowned. Next engine work is trial object contacts/drawing,
map storage/visibility/streaming and mission/editor sequencing, alongside main
matching gaps, full boundary/SDK/data audits and ordinary-play validation. The
complete multi-image goal remains active.


## Trial object contacts, frame dispatch and cleanup (2026-11-24)

The shared map helpers/loading graphics were committed as `aa9642f` (Codex).
Three trial-specific object functions now have complete matching scalar C:
UpdateMapObjectContacts at 80047b88 / 1,620 bytes, DrawMapObjects at 8004980c /
248 bytes, and FreeMapObjects at 80049904 / sixty bytes. Their 1,928 text bytes
and the contact switch table's 48 bytes at 80012b9c match under the unchanged
pinned compiler profile. Main code is unchanged; its header now declares trial's
separate static model-pointer table.

Trial contact handling is substantially different from main's 4,164-byte body.
Eight kinds (4, 5, 6, 7, 11, 13, 14, 15) have handlers. It omits the campaign
map-cell gate, rolling/paired-door/collapse handlers and item-drop RNG. The
11/13/15 weapon path copies all four translation words, subtracts 500 on each
axis and uses a fixed 1,000-unit fragment cube. Impact paths preserve the fourth
bounds word. Models are loaded directly from a static pointer table at 800bcc50,
not main's allocated pointer list. Both original local vectors are initialized;
the unused second vector is present in the retail instructions, not added for
matching. Door exclusion masks, negative action-count behavior, slot removal,
attacker capture and the explosion's object-index exclusion are preserved.

The frame routine burns every body contact without main's actor-kind/flag filter.
It retains the previous flame slot, removes that collision after iteration,
then draws static objects, draws dynamic objects, updates contacts and finally
updates actions. The map drawing caller at 8004f338 passes ModelDepthLimit << 4.
Cleanup frees static/dynamic/action arrays in that order without clearing their
stored pointers; model ownership is separate. No direct call or aligned stored
pointer to this cleanup entry was found in trial or its three modules; its
indirect reachability remains open.

check_trial_map_contacts.py links all 205 exact executable units and 38 AI-module
units independently, and passes original/rebuilt/source comparisons:

- 599 contact cases cover every handled/ignored kind, low flag masks, first-match
  lookup, negative counts and collision slots, missing models, ignored cell
  indices, contact bits 0/31/63, narrowed distances, wrapped fragment coordinates,
  retained VECTOR padding and live count/player/owner/model/array changes.
- 129 dispatcher cases cover every actor-kind/flag combination used by the old
  campaign gate, absent/negative/present flame slots, body masks, live actor
  position changes, signed distance forwarding and draw-to-contact mutation.
- Eight scenarios each run two six-frame contact cycles: 96 carried frames through
  actual frame dispatch and contacts. Empty frames, contact onset, single effects,
  disabled/destroyed records, action-state retention and explicit rearming of the
  same owned slots agree.
- Ten cleanup cases each call twice, covering all array-free permutations,
  aliases, null/interior/unknown pointers, live pointer changes, coalescing and
  the retained model table/array pointers. Sixty actual frees execute.

Across these runs there are 824 contact updates, 2,120 collision queries, 184
removals, 42 lookups, 73 actual AI alert publications, 89 fragment requests,
22 explosions and 28 burns. All 225 dispatched frames retain static/dynamic/
contact/action ordering. Complete owned state/guards, both local vectors,
ordered callbacks and returning ABI agree. Collision iteration/removal, lookup,
AI alerts and heap free execute. Drawing, object-action updates, rumble, sound,
burn, fragment and explosion construction are supplied boundaries. No complete
object animation, rendered output or ordinary-play proof is claimed.

Required check-all passes all thirteen images; test passes 34 tool tests and
229-file Python lint/format checks. Trial reaches 294 exact C functions / 113,888
text bytes in 204 C units, plus 510 read-only bytes and one separate 108-byte
assembly body. Its partial inventory has 306 reviewed entries: 294 C, one assembly
and eleven drafts. Global exact C reaches 867 image-local functions / 434,852
text bytes in 642 C units. Main remains 479 exact C bodies and 35 drafts.

Next is trial UpdateMapObjectActions at 80043718..80043c58, already called by the
new frame dispatcher, followed by object loading/static/dynamic drawing and map
storage/visibility/streaming. The larger mission/editor paths, remaining main
matches, full image/SDK/data/indirect audits and ordinary-play validation remain
open. The full multi-image goal stays active.


## Trial object actions and contact-to-action frames (2026-11-24)

The contact/frame/cleanup increment was committed as `a474bc1` (Codex).
UpdateMapObjectActions at 80043718..80043c58 now has complete readable exact C:
1,344 text bytes and its 64-byte switch table at 80012ad8. The separate trial
source retains verified main logic for kinds 5/6/7/10..15, removes the campaign
moving/paired-door and rolling branches, and uses trial's static model table.
Its only direct caller in the executable is DrawMapObjects at 800498e0; no direct
call or aligned pointer was found in the three trial overlays. The descriptive
identity follows those callers and original instructions, not T2 debug symbols.

The body retains both real local-vector initializations, the 88-byte frame and
all full-vector/padding accesses. Kind 5 expires after low timer 60, kinds 10..13
after 150 and 14/15 after 300. Kinds 6/7 clear their active bit while incrementing;
without external reactivation they stop advancing. Both collapse paths cache the
signed target and reload current array/model pointers across callbacks. Kind 6
creates fragments at state 31 before its destruction sound and terrain probe;
kind 7 probes/moves first and creates fragments at 41 after that sound. Terrain
height return values are ignored; the current-node pointer controls the edits.
Material stores use the low byte of the current action count. These behaviors
and the untouched fourth extent word are preserved.

check_trial_map_contacts.py now executes actual actions in every frame case,
using all 206 exact executable units and 38 AI-module units independently.
Its original 599 contacts, 129 dispatcher cases, 96 carried contact frames and
ten repeated-cleanup scenarios still pass with the tighter integration. Another
428 action cases cover active/inactive/ignored kinds, timer edges and wrap,
signed counts/targets, rows through index 256, null/alternate terrain nodes,
ignored height returns, wrapped position/node arithmetic and live pointer,
state, target, count, model, bounds and local-vector changes.

Another 1,442 carried steps cover six timer lifetimes, stalled and explicitly
reactivated collapse sequences, and 130 actual contact/action frames. A persistent
kind-5 body contact triggers at frames 0, 61 and 122, after expiry permits the next
contact. Collapse reactivation remains an explicit owned input; static/dynamic
drawing is still supplied. Contact-triggered state 8032 now reaches the real
collapse/deactivation code in the same frame. The contact and action stack locals
overlap; their complete 40-byte union is retained and checked across frames,
without resetting the stack or excluding padding.

Per build there are 954 contact updates, 2,095 action updates, 2,510 collision
queries, 184 removals, 42 lookups, 76 AI alerts, 189 fragment requests, 22 explosions,
28 burns, 209 terrain replies and sixty frees. All 355 dispatched frames execute
contact/action code in the original order. Complete owned state/guards, ordered
callbacks and returning ABI agree between original, rebuilt and independent C.
Terrain replies, drawing, effect construction, sound and rumble remain supplied;
these are CPU fixtures, not ordinary-play recordings or rendered validation.

The unchanged main action regression passes 626 cases. Required check-all passes
all thirteen images; test passes 34 tool tests and 229-file Python lint/format
checks. Trial reaches 295 exact C functions / 115,232 text bytes in 205 C units,
plus 574 read-only bytes and one separate 108-byte assembly body. Its partial
inventory has 307 reviewed entries: 295 C, one assembly and eleven drafts.
Global exact C reaches 868 image-local functions / 436,196 text bytes in 643 C
units. Main remains 479 exact C functions with 35 drafts.

Next are trial object loading, collision registration, static/dynamic drawing
and map storage/visibility/streaming, alongside the remaining main matches,
complete inventories/SDK/data/indirect audits, mission/editor modules and ordinary
play. No generated outputs or game assets are committed. The full goal stays active.


## Trial object rendering, remnants and flame frames (2026-11-24)

The action/controller increment was committed as `32b49e2` (Codex). The six
remaining rendering/remnant bodies at 800482f0..8004980c now have readable C.
Four match under the unchanged pinned profile: DrawMapObjectFlame at 800482f0 /
704 bytes, CreateMapObjectRemnant at 800489b8 / 1,148, FreeMapObjectRemnant at
80048e34 / 96, and DrawBreakingMapObject at 80048e94 / 1,004. Their three units
add 2,952 exact text bytes. Static drawing at 800485b0 / 1,032 and dynamic drawing
at 80049280 / 1,420 are complete behavior-checked drafts, with eight projection
argument scheduling/register words and 28 loop/model-table register/save words
still differing. They remain outside the matching manifest.

Trial static drawing skips negative/effect kinds. Headers at least 2,000 use
full distance and bypass pitch/screen tests; other models use wrapped distance*3
with signed division by four. The >=700 draw flag remains, but the campaign's
near-pitch exception, alternate camera origin, effect/sound paths and unconditional
final flag are absent. Static X rotation is retained. Dynamic drawing omits the
campaign cell gate and kind-19 collision exclusion, keeps state advancement
before visibility, and uses trial placement parameters for flame offsets.

The remnant algorithm preserves four allocations, cached source header versus
live model reads, complete root/part copies, three-face truncation, signed vertex
offsets, UV byte wrapping and attacker yaw stored in the copied signature field.
The falling/tilting routine omits the campaign state-30 sound, retains signed
narrowing and both model submissions, and releases the resource after state 80.
Flame drawing uses direct XYZ, variant scales 4096/2048, phase reset when depth
is nonpositive, all-kind collider allocation, and a live low-byte phase reload
after callbacks. Divide-by-zero traps and the unwritten fourth coordinate word
remain visible. No code/data/BSS padding or compiler-specific scaffolding is added.

check_trial_map_rendering.py executes all 209 exact executable units plus both
drawing drafts independently. The original/rebuilt/source comparisons pass:

- 71 resource cases, reusing the main remnant oracle with explicit trial heap,
  static-table and YXZ transform bindings. Allocation-time model changes,
  signed face/vertex edges, UV wrapping, full copies and cleanup aliases agree.
- 537 drawing cases for height/distance/pitch boundaries, old near/cell gates,
  model/count/kind handling, negative counts, wrapped arithmetic, retained X,
  full-width versus short screen results, trial flame variants and live changes.
- 893 flame cases, including 84 original division traps, invisible/visible phases,
  kind scales, slot/count edges, callbacks and preserved low-byte phase bits.
- Five complete breaking lifetimes: 420 dynamic-draw ticks, twenty allocations,
  actual remnant creation and coalesced cleanup, including tilted YXZ transforms.
- Three full flame frame sequences: 540 DrawMapObjects calls. Projection is
  invisible for frames 20..24; collisions allocate at frames 70, 117 and 164 in
  each sequence. Nine allocations and removals execute through actual drawing,
  collision, contact and action code. The latter two stages have no active object
  work in these flame-only scenes, but their writes over the drawing local vector
  are checked.

Per build the suite records 77 creations, 308 allocations, 304 releases, 3,079
coordinate updates, 1,723 model submissions, 325 collision operations, 1,473
projections and 1,122 sprite submissions. Guards cover heap, source models,
objects, globals, collisions and initialized local buffers, with full callback
payloads and returning ABI. The original division traps bypass returning-ABI
claims. Projection/screen replies, final submissions and object collision
registration remain supplied. These are CPU lifetimes, not rendered output or
ordinary-play recordings.

The unchanged main expectations pass 71 remnant, 23 paired-model and sixty blend
cases after adapting the shared fixture. Trial contacts/actions also pass with
all 247 exact executable/AI units. Required check-all passes thirteen images;
test passes 34 tool tests and 230-file Python lint/format checks.

Trial reaches 299 exact C functions / 118,184 text bytes in 208 C units, with
574 read-only bytes and the separate 108-byte assembly body unchanged. Its
313-entry partial inventory contains 299 exact C, one assembly and thirteen
drafts. Global exact C reaches 872 image-local bodies / 439,148 text bytes in
646 C units. Main remains 479 exact C functions and 35 drafts.

Next are RegisterMapObjectCollision at 800478e0 / 600 bytes, trial object/model
loading and the earlier 80043d00..800478e0 object/control span, then map storage/
visibility/streaming and mission/editor modules. The registration body uses fixed
kind-specific dimensions and skips kind 18; unhandled kinds retain incoming
register values, an unresolved source/behavior boundary that must not be silently
initialized. Remaining main/trial matching gaps, complete inventories/SDK/data/
indirect audits and ordinary play stay open. No game assets or generated outputs
are committed; the full multi-image goal remains active.


## Trial object registration and visibility lifetimes (2026-11-24)

The rendering/remnant increment was committed as `7e859a5` (Codex).
RegisterMapObjectCollision at 800478e0 / 600 bytes now has a complete readable
draft in nonmatching/trial.exe/map_object_collision.c. Six instructions at
80047950..80047964 still differ in base/index address setup; the remaining 144
instructions and 56-byte frame match. The draft stays outside the matching
manifest. No padding, pinned registers, barriers or inline assembly is used.

Trial registers only an exact -1 collision sentinel and skips kind 18. Its fixed
kind-specific dimensions replace campaign model bounds. Kind 5 retains four live
yaw/list reads through actual SDK trigonometry; kinds 11/13/15 use the placement
field plus 300 for height, narrowing only at the final stores. Flags and owner
are written before dimension handling. Unhandled kinds use incoming S4/S3/S0 low
halves. This is preserved and checked under the pinned compiler; it is not a
portable-C initialization guarantee. Whether loading admits those kinds remains
an open input-domain question.

check_trial_map_rendering.py now executes object registration in all three builds
instead of supplying it. All 209 exact executable units and three complete drafts
are independently linked. New checks pass 875 registration cases and 98 carried
register/remove steps, including all handled kinds, height/yaw narrowing edges,
three incoming register patterns for unhandled kinds, non--1 sentinels, signed
index wrapping, ignored object counts, collision counts -1/0/63/64 and callback
changes to the array, yaw, kind and existing slot. Full collision records at each
trigonometric call establish flags/owner publication before arithmetic. Actual
slot allocation, clearing, SDK math and deferred removal execute. Three overflow
diagnostic calls are checked and supplied.

Eleven additional scenes carry 990 full DrawMapObjects frames through eight
visible/two hidden frames per group. They allocate and remove 91 contacts, retain
existing slots across consecutive visible frames, and cover fixed, rotated,
height-derived, flame and unhandled kinds. Actual drawing, registration/removal,
contact and action stages execute; the last two receive empty contact/action
inputs. The prior 71 remnant cases, 537 drawing cases, 893 flame cases (84 traps),
420 breaking ticks and 540 flame frames still pass. Projection/screen replies,
final submissions and overflow output remain supplied. These are CPU fixtures,
not ordinary-play captures or visible rendering evidence.

Required check-all passes all thirteen images; test passes 34 tool tests and
230-file Python lint/format checks. Trial's partial inventory is now 314 reviewed
entries: 299 exact C functions, one assembly body and fourteen complete drafts.
Exact coverage is unchanged: trial 118,184 text bytes / 208 C units; global 872
image-local functions / 439,148 text bytes / 646 C units. Main remains 479 exact
C functions and 35 drafts.

Next are trial object/model loading and the earlier 80043d00..800478e0 span,
particularly the candidate initializer beginning at 800469f4 and its placement
tables. This should resolve the valid kind/height/variant domain before broader
map storage, visibility, streaming and editor work. The registration match,
remaining main/trial drafts, full inventories/SDK/data/indirect audits and ordinary
play remain open. No game assets or generated outputs are committed; the full
multi-image goal stays active.

## Trial grid object placement and trap assignment (2026-11-24)

Collision registration was committed as `99fd05d` (Codex). Four further trial
boundaries now have complete readable source, derived from T2 instructions and
checked against the initializer's caller at 80050c68:

- FindTrialTrapTarget, 800455f8 / 292 bytes: complete draft, seven register words
  differ. The signed-short selection and used counters, wrapped Manhattan
  distance, strict first-target ties and reuse rules are retained.
- TagTrialActionSurface, 8004571c / 236 bytes: exact C. The first strictly
  containing terrain rectangle at the requested height receives material 0400
  plus the low seven action bits, retaining the original high material nibble.
- IsTrialTrapCovered, 800463e0 / 324 bytes: complete draft with 41 differing
  address/arithmetic scheduling words. It uses rotated 200-unit probe offsets
  and a strict surface-height test, with no new grid bounds checks.
- InitTrialMapObjects, 800469f4 / 3,820 bytes: complete draft compiling to 3,176
  bytes, with a 104-byte frame against retail's 112. Matching remains open;
  no register pins, padding or instruction replacement is introduced.

The new trial_map.h describes the verified 12-byte grid cell, four-byte object
definition and four-byte trap target. The 32-by-32 grid, twelve model slots and
definition table are separate from campaign file rows. T1's trial grid has a
different format; its collision-map source was only a geometry reference.
The new names are descriptive identities, not recovered T2 debug symbols.

Placement initializes model height metadata, counts objects/actions/traps,
allocates and clears static/dynamic/action/temporary-target arrays in that order,
fills object records, then associates switches with trap targets. It preserves
zero-sized allocations, kind-specific yaw masks, flame orientation narrowing,
signed-short trap Y values, live metadata reloads, finalization and temporary
target release. Cleanup executes the existing exact FreeMapObjects body.

The original count pass includes switches in grid order while the fill pass
gives object actions priority. With enough early switches, the fill can write
more dynamic records than were counted and allocated. Eighteen cap layouts
explicitly check those different counts and all resulting heap bytes. This
behavior is retained. A supplied footprint mutation also makes a previously
counted trap covered before target filling: the later selection still uses the
original target count and can select a cleared, unfilled target entry.

The recovered initializer constructs collision kinds 4/5/6/7/11/13/14/15 and
flame kind 18. This resolves the ordinary record kinds produced by this entry,
without proving all callers or other constructors. The existing `cell` field
holds unsigned definition height times 100 for breakable kinds and 10/20/30/70
hexadecimal variant flags for flames. Registration's inherited dimensions on
other kinds remain preserved; no global field rename or initialization is added.

check_trial_map_loading.py passes 3,208 owned helper cases and 288 layouts / 302
carried load-free lifetimes in original, rebuilt and independently linked source.
Its 213 source units comprise 210 exact executable units and these three drafts.
The fixture compares guarded grid/metadata/models/nodes, the full 256-KiB owned
heap, ordered callback payloads and returning ABI. Actual allocation/free,
clearing, trap selection/coverage, tagging and cleanup execute. Footprint
adjustment, terrain shading and surface finalization remain supplied boundaries.
No ordinary play, rendered output, new captured RAM or full map construction is
claimed. The signed-short target loop's large-count wrap is not exercised.

The rendering regression passes with all 213 independent units, retaining 875
registration cases, 98 carried register/remove steps, 990 visibility frames,
71 resource cases, 537 drawing cases, 893 flame cases (84 division traps), 420
breaking ticks and 540 flame frames. Contacts/actions also pass with 248 exact
executable/AI units: 599 contact cases, 428 action cases, 129 dispatch cases,
96 contact frames, 1,442 action/frame steps and ten repeated cleanup cases.
Required check-all passes all thirteen exact images; test passes 34 tool tests
and 231-file Python lint/format checks.

Trial now has 300 exact C functions / 118,420 text bytes / 209 C units; its 574
read-only bytes and separate 108 assembly bytes are unchanged. The partial trial
inventory has 318 reviewed entries: 300 exact C, one assembly and seventeen
drafts. Global exact C is 873 image-local bodies / 439,384 text bytes / 647 units.
Main remains 479 exact C functions and 35 drafts.

Next are footprint adjustment at 80045808 / 680, its query at 80045ab0 / 344,
adjacency masks at 80045c08 / 1,608, finalization at 80046250 / 400 and shading
at 80046524 / 712 and 800467ec / 520, followed by the preceding object/model
resource path at 80043d00..80045454. Complete map/editor recovery, remaining
matches, full inventories/SDK/data/indirect audits and ordinary play remain open.

## Trial footprint masks and terrain shading (2026-11-24)

Grid placement was committed as `8717516` (Codex). Its six terrain-helper
boundaries now have complete readable C. Three match exactly, adding 1,600 text
bytes: ApplyTrialObjectFootprint at 80045808 / 680, FinalizeTrialObjectSurfaces at
80046250 / 400 and ShadeTrialObjectTerrain at 800467ec / 520. Three remain drafts:
GetTrialObjectFootprint at 80045ab0 emits 348 versus 344 bytes;
ExtendTrialObjectFootprint at 80045c08 emits 1,560 versus 1,608;
ShadeTrialTerrainModel at 80046524 emits 708 versus 712. No padding, register pins
or instruction substitution is introduced.

Footprint placement splits the matching floor and raised surfaces into 4-by-4
coverage masks for shape kinds 1/2/4, uses strict rectangle edges and only tags a
raised surface at height >= -600. Kinds 0/3 return early. Other kinds leave the
mask unwritten: original and pinned exact C use incoming T3's low half. Thirty-three
owned cases retain this behavior with three register seeds; ordinary reachability
of those kinds remains unproved. The C does not promise portable uninitialized
behavior under another compiler.

The query preserves empty-cell and signed-short height rules. Extension consults
all existing neighbors in row order, clips edges/corners using the original
shape, combines live masks, and converts recognized rectangular raised masks to
50-unit coordinate trims. Finalization finds the first eligible containing pair,
orders it by height and resumes after the second node, including skipped
intermediate surfaces. It retains equal-height ordering, aliasing and narrowing.

Shading walks four face vertices, skips exactly offset -1 and positive vertex Y,
retains signed offset alignment and applies rotation half-plane gates. Texture
page 0800 uses 500/1000/500 distance divisors and an eight-step cutoff; other
pages use 500 in each axis, horizontal limits and a ten-step cutoff. Shade bytes
are 1-distance with distance clamped to at least two. The dispatcher visits four
chunks in fixed order using signed division/remainder and short rotation transport.
It adds no new grid or model-pointer checks.

trial_map.h now expresses the cell grid as [32][32], adds the flat sixteen-model
terrain table and names three footprint-mask tables. Those data spans remain raw
ownership; the checker supplies owned values. The grid declaration changes the
complete initializer draft to 3,208 bytes with a 120-byte frame against retail's
3,820/112; it remains nonmatching. Coverage testing of its existing cap, mutation
and cleanup cases is retained. The trap-coverage draft still has 41 differences.

check_trial_map_terrain.py links 219 independent units: 213 exact executable units
and six drafts. All 3,313 helper cases pass: 1,280 footprint queries, 648 placements,
643 extensions, 38 finalizations, 479 model-shading cases and 225 dispatcher cases.
They cover mask types, all edges/corners, rectangle trimming, full-width arithmetic,
inherited registers, aliased nodes/header data, live queries and shading cutoffs.
The dispatcher-only cases supply its model leaf to observe out-of-grid arguments;
the other cases and twelve integrated layouts execute every recovered helper.

Those layouts carry model shade bytes, node masks and heap state through 36 actual
load/free lifetimes. All footprint, neighbor-query, extension, finalization and
shading calls execute with the existing placement, trap, allocator and cleanup
source. The independent scalar oracle compares the full guarded owned state,
ordered payloads and returning ABI. Model resources and initial surfaces are
synthetic inputs; there is no asset loading, GPU or ordinary-play claim.

The original loading fixture also passes its 3,208 helper cases and 288 layouts /
302 load-free lifetimes with 216 units. Required check-all passes all thirteen
exact images; test passes 34 tool tests and 232-file Python lint/format checks.
Trial now has 303 exact C functions / 120,020 text bytes in 212 C units, plus the
unchanged 574 read-only bytes and separate 108 assembly bytes. Its partial inventory
has 324 reviewed entries: 303 exact C, one assembly and twenty drafts. Global exact
C is 876 image-local bodies / 440,984 text bytes / 650 units; main is unchanged.

The estimated resource span was 80043d00..80045454; the subsequent milestone
corrects that address. The broader trial map builder around the initializer's
80050c68 caller also remains to recover. Remaining matching
gaps, map/editor logic, complete inventories/SDK/data/indirect audits and ordinary
play remain open; the full multi-image goal is active.

## Trial theme resources and packed-map decoding (2026-11-24)

The preceding terrain milestone was committed as `7b76d25` (Codex). Investigation
corrects the earlier resource-path estimate: 80043d00..80044204 is the trial
terrain-effect dispatcher, followed by HUD code through 80045454. The actual
theme loader starts at 8004c66c. The terrain-effect variant remains useful engine
work: its death-camera exclusions and arrow direction differ from the campaign.
Those differences are research notes, not recovered C coverage.

Four new functions match exactly, adding 676 text bytes: FreeTrialMap at 8004cbe0
/ 240, FreeTrialMapTheme at 8004ccd0 / 192, FindTrialTerrainVariant at 8004cd90 /
132 and FreeTrialTerrainModels at 8004f40c / 112. Two additional complete trial C
drafts recover LoadTrialMapTheme at 8004c66c / 1,396 and DecodeTrialMap at 8004ce14
/ 612; they emit 1,384 and 596 bytes respectively. The loader retains the retail
56-byte frame; the decoder has a 40-byte frame versus 48. The existing shared
main pack-loader draft is now verified in trial at 80015760 / 240: only eight
frame/save instructions differ, with a 32-byte frame versus 112. These three
drafts stay outside exact C coverage. No fake padding or compiler barriers are
introduced.

The resource loader copies theme groups and definitions, loads two texture
archives from a temporary file pack, unloads that pack, then separately owns
terrain-source and object-model archives. It creates model instances, initializes
or retains layout/settings, allocates a 33-by-33 twelve-byte workspace, and
requests terrain construction for all 1,024 cells in row order. Source model
tables and the sixteen generated map chunks have separate lifetimes. Full cleanup
also releases build scratch and generated chunks; the mapmake theme-only path
leaves those intact. Archive globals remain stored after release. A zero object
model count skips its archive release; negative counts still release that archive.
Loops reload live counts, and chunk cleanup reloads its model pointer after
freeing the header.

The packed map contains two-byte cells, expanded into the already recovered
twelve-byte working grid. This corrects earlier wording that compared the expanded
T2 grid directly with T1's packed cells. The decoder names terrain variant/model
and placement bytes, copies definition heights/actions, and removes objects at
active placements. Twenty 164-byte placement records supply kind/column/row; other
fields remain unresolved. Duplicate placements overwrite the cell index but each
counts as active. High terrain, action group 5000 and missing 0431 material bits
trigger the original default-tile replacement without resetting rotations. The
lookup searches the model count even though loading copies the separate group
count; no corrective bounds or count checks are added.

check_trial_map_resources.py passes 218 owned cases/operations in retail, rebuilt
and 220 independently linked units: 110 variant queries, nineteen complete map
decodes, 28 loads, 44 cleanup calls and seventeen chunk-release calls. Twenty-four
loads form twelve repeated two-cycle lifetimes. Checks compare guarded metadata,
the full 256-KiB heap, exact callback order/payloads and returning ABI. Cases cover
all action/height combinations, packed-input aliasing, duplicate/out-of-grid
placements, first-match ordering, signed and oversized group-entry counts,
two-byte-aligned metadata, layout retention, short theme/flag transport, already
relocated model archives, null workspace, count changes during callbacks and model
pointer replacement during chunk release. Zero-count archive leaks and retained
pointers are compared as original behavior.

New routines have scalar state/order oracles, using previously verified heap,
model and TIM components for their leaf results. Actual pack loading/lookup,
string formatting, bundle relocation, model construction, texture parsing,
decoding and cleanup execute. File acquisition/VSync registration, GPU uploads/
sync and UpdateTrialTerrainCell at 8004f4ac remain supplied. Synthetic files are
owned inputs, not captured assets. This does not establish actual disc transport,
complete terrain construction, rendered output or ordinary play.

The terrain regression retains all 3,313 helper cases and 36 integrated placement/
terrain lifetimes, now with 223 independent units. Required check-all passes all
thirteen exact images; test passes 34 tool tests and 233-file Python lint/format
checks. Trial now has 307 exact C functions / 120,696 text bytes / 216 C units,
with unchanged 574 read-only and 108 assembly bytes. Its partial inventory has
331 reviewed entries: 307 exact C, one assembly and 23 complete drafts. Global
exact C is 880 image-local bodies / 441,660 text bytes / 654 units. Main remains
479 exact C and 35 drafts; ordinary-play evidence is unchanged.
The reviewed TSV's spans and source ownership are checked directly. The generic
inventory command has no TRIAL.EXE region configured yet, so no complete automated
trial census or denominator is claimed.

Next recover terrain-cell construction at 8004f4ac and its height helper at
8004f47c / 48, then the generated terrain builder starting at 8004d078 and the
broader 80050c68 map/object initialization path. Close the new matching gaps and
connect actual resources to generated surfaces and object placement. The trial
terrain-trigger variant at 80043d00 is another game/engine target. Remaining
main/module drafts, other images, full inventories/SDK/data/indirect audits and
ordinary play remain required; the full multi-image goal stays active.

## Trial terrain lighting and resource-cache integration (2026-11-24)

Theme resource recovery was committed as `a810110` (Codex). The next boundary at
8004f4ac prepares lighting samples rather than geometry, so its provisional
UpdateTrialTerrainCell name is now UpdateTrialTerrainLighting. Both the loader
and resource fixture use the verified signed-short variation argument. Its
33-by-33 workspace has twelve-byte records: eleven shade samples and one byte
left untouched by lighting. TrialTerrainWorkspace now has that explicit type.

GetTrialTerrainLightHeights at 8004f47c / 48 matches exactly, including intermediate
halfword stores when its output aliases the input cell. Complete readable C also
recovers UpdateTrialTerrainLighting at 8004f4ac / 2,236 and ShadeTrialTerrainFace
at 8004fd68 / 1,584. They currently emit 2,176 and 1,548 bytes with the retail
184/40-byte frames. They remain drafts; neither length nor approximate semantics
is counted as a match. No compiler-only padding, barriers or register pins are
added.

Lighting samples the center and present neighbors in the original order, caching
two height values per cell. Four corners use different four-neighbor sets. Each
of eleven height levels combines above/equal masks, slope bit 2, tile rotation,
directional bias and mask corrections. Optional variation consumes the actual
RNG only for full coverage/equality masks, with a second draw on a one-in-six
result. Clamping produces the stored shade byte. Absent neighbors retain null
pointers and zero heights: at level zero, retail can read action/rotation through
those pointers into low RAM. C and the fixture preserve those reads without new
guards. Their effects on ordinary rendering remain unverified.

The face shader decodes bank, height and kind from the existing texture-page
halfword and selects cache corners/channels through three tables. Slopes can
write only three shade bytes, leaving the fourth and every paired shade byte
unchanged. Kind-4/5's first rotation index is unmasked; subsequent indices wrap.
Negative channel indices and sequential aliases remain. The new names and types
come from T2 accesses and mesh caller 8004da84; T1 is conceptual context only.

check_trial_terrain_lighting.py passes 2,220 helper cases in retail, rebuilt and
223 independently linked units: 35 height conversions/aliases, 2,144 face-shading
cases, forty lighting neighborhoods and one division trap from an intentionally
malformed brightness table. It checks both banks, all eight kinds/heights, slope
and rotation paths, retained bytes, cache/table aliases, low-RAM neighbor values,
live query/global changes, short transport, RNG and clamping. Trap checks compare
pre-trap state/call order; returning cases also check ABI.

Four carried theme load/free lifetimes execute the actual lighting routine for
all 1,024 cells and consume the resulting cache in 32 actual face-shader calls.
Scalar oracles cover the new code; already verified model/TIM/heap components
support the existing resource oracle. Per-build observations include 35,620
height calls, 2,176 face calls, 181,984 clamps and 248 RNG draws. Metadata, model
archives, the owned 256-KiB heap, caches, guards and ordered calls agree. File/GPU
transport remains supplied; this is not generated-mesh, rendered-output or
ordinary-play evidence.

The original resource checker retains all 218 cases/operations with 221 units.
Required check-all passes all thirteen images; test passes 34 tool tests and
234-file Python lint/format checks. Exact C now totals 881 image-local functions /
441,708 text bytes / 655 units. Trial is 308 exact C / 120,744 text bytes / 217 C
units, plus the unchanged read-only/assembly spans. Its partial inventory has
334 reviewed entries: 308 exact C, one assembly and 25 complete drafts. Main is
unchanged at 479 exact C and 35 drafts. Full trial census and ordinary play remain
open.

Next recover the mesh functions at 8004d078..8004df98 and 8004df98..8004f150, their
8004f150..8004f30c orchestration and 8004f30c..8004f40c neighbor, then connect them
to actual resource loading, lighting and cleanup. Their return-delimited spans
are research boundaries pending full review. Continue through the collision-map
construction path around 80050398..80050cac and the 80050c68 object initializer.
The matching gaps, trial terrain-effect variant, remaining main/module drafts,
other images, complete inventories/SDK/data/indirect audits and ordinary-play
verification remain required. The full multi-image goal stays active.


## Trial terrain face preparation and build/draw orchestration (2026-11-24)

Lighting/resource-cache recovery was committed as `3f476ed` (Codex). Full review
of 8004d078..8004df98 identifies face preparation rather than vertex creation.
Its only direct trial caller is the chunk builder at 8004ed30; mapmake also calls
it at 800cea6c. Complete readable C now recovers this 3,872-byte body as
PrepareTrialTerrainFaces. It emits 3,696 bytes with a 104-byte frame versus retail's
136; unused local flag stores, register allocation and scheduling remain matching
work. No padding, barriers or register pins are added, and the draft contributes
no exact C bytes.

The routine caches four neighbor-side height limits before shading every face.
Slope adjustments depend on cardinal direction and cancel for certain equal,
parallel slopes. Both height banks, zero-height cases and map-edge rules remain.
It then applies mode-dependent face removal, water-like top-face UV changes,
hidden-side culling and optional band merging. Merges can copy into faces three
or four records earlier, or consume a face four records later. They retain the
original texture/shade edits, triangle markers and zero-offset removal. No new
bounds checks are introduced. The merge flag is the halfword at GP+446.

BuildTrialTerrainModels at 8004f150 / 444 and DrawTrialTerrain at 8004f30c / 256
match exactly. The builder updates all 1,024 lighting cells with variation enabled,
resets the chunk count, requests sixteen eight-by-eight chunks and translates each
root before updating its transform and incrementing the live short count. The
draw wrapper updates visibility, submits map objects, selects mode 3 and visits
all sixteen model slots, independent of the chunk count. Nonzero header signatures
control submission; a -1 draw result does not clear the signature. Eight actual
RNG calls then update color entries 248..255, reloading the current color-table
pointer after every draw.

check_trial_terrain_faces.py passes 687 standalone cases: 108 complete face
batches, 512 focused merges, 48 equal-neighbor slope cases, fifteen short/count
cases and four cache/cell/callback aliases. It checks both banks, all side kinds
and height bands, all rotations, corners, signed modes/counts, cached limits and
live action/rotation/merge/tick changes. All guarded state, ordered callbacks and
returning ABI agree in retail, rebuilt and independently linked C.

Four carried theme/build/draw/free lifetimes execute actual pack lookup,
relocation, TIM/model construction, decoding, both lighting passes, face shading,
transforms, RNG and cleanup. Eight integrated batches consume the generated cache
in 1,024 face-shader calls. Callback cases change the live chunk count across
short overflow, alias a later draw slot, retain rejected signatures and change the
color table/RNG seed between writes. Supplied chunk-builder results are explicitly
owned model stand-ins; actual chunk geometry, visibility, file/GPU transport and
final object/model submissions remain supplied. No generated-mesh, rendered-output
or ordinary-play claim follows from these CPU checks.

The fixture links 226 units independently: 220 exact executable units including
one assembly body, plus six drafts. Per-build totals include 695 preparation
calls, 21,526 face-shader calls, 8,192 lighting entries, 70,688 height queries,
360,448 clamps, 45,845 RNG draws, 64 supplied chunks and 196 actual transform
updates. Scalar oracles cover the new routines; previously verified heap/model/
TIM components support resource ownership. Required check-all passes all thirteen
exact images; test passes 34 tool tests and 235-file Python lint/format checks.

Trial now has 310 exact C functions / 121,444 text bytes / 219 C units; its 574
read-only and 108 assembly bytes are unchanged. The partial reviewed TSV has
337 entries: 310 exact C, one assembly and 26 drafts. Global exact C is 883
image-local bodies / 442,408 text bytes / 657 units. Main remains 479 exact C
and 35 drafts. The generic trial census is still unconfigured and no complete
function denominator is claimed. Ordinary-play evidence is unchanged.

Next recover BuildTrialTerrainChunk at 8004df98..8004f150 / 4,536. Its reviewed
calls allocate per-cell twelve-byte vertex records, copy/rotate source-model
vertices, identify shared vertices, prepare faces, remap offsets, resize/compact
the final allocation and create a model instance. The body still needs complete
C and an independent scalar oracle. Its fixed scratchpad vertex/face temporaries,
64 temporary allocations, signed counts and 32-byte settings/header copy require
careful ownership and alias checks. UpdateTrialTerrainVisibility at
80051bf0..80051e40 / 592 is also bound but has no recovered source yet; it clears
signatures then uses distance and screen tests. Neither binding is counted as a
reviewed recovered function. Continue with collision construction around
80050398..80050cac and object initialization at 80050c68. Close the matching gaps,
recover the terrain-trigger variant and other images/modules, audit full
inventories/SDK/data/indirect ownership and obtain ordinary-play evidence. The
complete multi-image goal stays active.


## Trial chunk geometry and complete owned map-model lifetimes (2026-11-24)

The face/build/draw increment was committed as `601618c` (Codex). Complete C now
recovers BuildTrialTerrainChunk at 8004df98..8004f150 / 4,536, called at 8004f21c.
It emits 4,524 bytes with a 1,672-byte frame versus retail's 1,680. The separate
first-tile classification path and flat 64-entry temporary array are retained.
Instruction/register/frame differences remain; this is a verified draft, not an
exact match, and no padding, barriers or pinned registers are introduced.

Each of 64 tiles allocates twelve-byte vertex records sized from the source
header's signed-short total count. Only the first part is traversed, using its
signed 32-bit count. Rotation chooses X/Z corners from the original sign tests,
then applies local two-thousand-unit offsets with short wrapping. Source Y and
pad values are copied. Left and then above neighbors are searched in order. An
above match can replace the left link while both earlier vertices remain marked
for retention. A copied shared vertex's source pad is not cleared: pad value 2
can cause an extra packed vertex even when the record already has a shared link.

The first tile seeds retention independently. Other unshared vertices retain
boundaries and slope-specific intermediate heights; omitted vertices keep flag 1.
Retained records receive packed indices before copying through the fixed
scratchpad vertex at 1f800000. Vertex capacities/counts round to multiples of three
using signed-short arithmetic. Faces copy through a 44-record local array, execute
actual preparation, and copy through scratchpad 1f800008. All-zero offsets remove
a face; exactly -1 in the fourth offset selects three-vertex remapping. Shared
indices are followed once. An unshared omitted vertex still maps through its pad
value 1; no validity repair is added. All temporaries are freed before resizing,
compaction, header initialization and actual model creation.

The provisional TrialMapSettings field at 800c0080 is now the typed
TrialTerrainHeaderTemplate. The loader's former indices 3/11 initialize its
part_count and first-part parent. It still emits 1,384 bytes for the 1,396-byte
retail body. Bounds at 80012e14 and the X/Z corner tables at 80083e94/80083e9c are
bound with reviewed scalar types; their raw data ownership is unchanged. Bounds
are captured once per chunk; corner tables are copied per vertex. The resource
fixture accepts optional owned terrain-model files without changing its defaults.

check_trial_terrain_mesh.py passes twelve standalone chunk/free cases and four
complete theme/build/draw/free lifetimes, in retail, rebuilt and 227 independent
units. It executes actual chunk generation in the existing full-map coordinator,
replacing the earlier supplied model stand-ins. Cases cover uniform/mixed/empty
models, all rotations, source pad retention, intermediate heights, short origins,
negative face and first-part counts with sufficient owned capacity, all 44 local
face slots, two-byte-aligned source data, zero-sign and wrapped corner coordinates,
and live changes to corner/bound/header/action/merge data. A separate scalar chunk
oracle uses previously verified heap/model/TIM components for leaf results.

Four carried map lifetimes use synthetic source-model archives through actual
pack lookup, relocation, model creation, decoding, both lighting passes, vertex
sharing, face preparation/remapping, compaction, root transforms and cleanup.
They perform 76 actual chunks including standalone cases, 4,864 preparation calls,
9,600 face-shader calls, 76 resizes/compactions and 104 model creations/releases.
All generated models, guarded metadata/cache state, the complete 256-KiB heap,
all 1,024 scratchpad bytes, callback order and returning ABI agree. Frame-local
face addresses are normalized while their input bytes and mesh outputs are
checked; generated code or captured assets are not fixture inputs. Visibility,
final object/model submission and file/GPU transport remain supplied. This proves
owned CPU mesh construction, not rendered output or ordinary play.

The original resource checker retains all 218 cases/operations with 223 units
after the typed-header and optional-model-input changes. Required check-all
passes all thirteen exact images; test passes 34 tool tests and 236-file Python
lint/format checks. Exact coverage stays 883 image-local C functions / 442,408 text
bytes / 657 units. Trial remains 310 exact C / 121,444 text bytes / 219 units,
plus unchanged 574 read-only and 108 assembly bytes. Its partial inventory grows
to 338 reviewed entries: 310 exact C, one assembly and 27 complete drafts. Main
remains 479 exact C and 35 drafts. Full trial census and ordinary play stay open.

Next recover UpdateTrialTerrainVisibility at 80051bf0..80051e40 / 592 and its
screen-test dependency at 80050cac..80051b20. This can replace the remaining
visibility boundary in the actual mesh lifetime, retaining GTE/projection limits.
Continue collision-map construction at 80050398..80050cac and object initialization
at 80050c68 to connect generated terrain to the existing placement checks. Close
the new 12-byte chunk gap and earlier matching gaps, recover remaining main/module
and other-image code, complete inventories/SDK/data/indirect ownership audits and
obtain ordinary-play evidence. The complete multi-image goal remains active.


## Trial terrain visibility and generated-map draw selection (2026-11-24)

The chunk increment was committed as `4dc42d1` (Codex). Two additional trial
functions now match completely: IsTrialTerrainOnScreen at 80050cac..80051b20 /
3,700 and UpdateTrialTerrainVisibility at 80051bf0..80051e40 / 592. Their main-image
counterparts supplied comparison candidates; trial instructions establish the
fixed sample extents, sixteen-model traversal and different distance thresholds.
The original frame sizes, short wrapping and inline GTE transport match under
the existing pinned settings, without compiler barriers or register pinning.

Visibility clears all sixteen signatures, loads zero GTE translation and the
view rotation, and caches (ModelDepthLimit << 4) + 15000 with original signed
wrapping. Root/camera deltas pass component and exact map-length checks. Distances
below 25000 select screen limits 480/384, distances above 32767 select 213/170,
and the middle band uses the pair table at 8007a2a0. Camera/table reads and the
final header pointer remain live; the model pointer and depth limit are cached.
The short predicate result is sign extended into the header signature.

The screen predicate constructs the center, eight +/-4000 corners and three
nine-point planes at +/-8000 in scratchpad, retaining pad words and the two
scratch extent words. It caches global limits, projects up to twelve triples,
and returns on the first inclusive XY hit. It ignores projection depth/flags;
scratch limits and future point inputs remain live. The existing GTE macros and
SDK projection entry preserve actual COP2 loads/stores.

check_trial_terrain_visibility.py passes 124 screen cases and 150 visibility
cases in retail, rebuilt and independently linked source. These cover every early
exit, rejected triples, signed/negative limits, large coordinate narrowing, all
axis/distance boundaries, wrapped depth, fixed sixteen-slot traversal and live
matrix/camera/depth/table/slot/header/scratch changes. Four complete theme load,
map build, draw and cleanup lifetimes now execute actual chunk geometry and
visibility. The existing mesh lifecycle accepts explicit state/oracle factories;
its original defaults remain available in the separate mesh checker.

The new checker links 229 independent units (222 exact executable units including
one assembly body, plus seven drafts). Its run performs 64 chunk constructions,
4,096 face-preparation calls, 6,144 face-shader calls, 92 model constructions and
releases, 154 visibility updates, 1,837 screen entries and 12,504 RTPT triples.
The complete heap, scratchpad and guarded model/cache/view state, projection
inputs, GTE control writes, callbacks and returning ABI agree with scalar
expectations. The existing SDK square-root implementation supplies that already
checked leaf result; no new body supplies its own expected answer. Projection
results, file/GPU transport and final object/model submissions remain supplied.
These checks establish owned CPU selection and lifetimes, not rendered output
or ordinary play.

Required check-all passes all thirteen exact images. Test passes 34 tool tests
and 237-file Python lint/format checks. Exact C is now 885 image-local functions /
446,700 text bytes / 659 units globally. Trial has 312 exact C / 125,736 text bytes /
221 units, plus unchanged 574 read-only and 108 assembly bytes. Its partial
inventory has 340 entries: 312 exact C, one assembly and 27 complete drafts.
Main remains 479 exact C and 35 drafts. No full trial denominator or new play
evidence is claimed.

Next recover the terrain-node count helper at 80050398..8005046c / 212, node
emitter at 8005046c..80050b94 / 1,832 and coordinator at 80050b94..80050cac / 280.
A boundary correction to earlier notes: 80050c68 is the coordinator's call site
for the already drafted InitTrialMapObjects at 800469f4, not a new initializer
entry. It next calls 8002e430 with the nodes/count; that dependency still needs
review. This should connect generated collision terrain to existing placement
and probe evidence. Close matching gaps (including the 12-byte chunk gap),
recover remaining images/modules, audit SDK/data/indirect ownership and complete
ordinary-play verification. The full multi-image goal stays active.

Initial follow-up inspection bounds the publication dependency at
8002e430..8002e680 / 592. It clears a 272-byte map at 800b87a0, installs
CurrentTerrain with origins -3200/-3200, four columns/rows and 1600-unit cells,
then consumes the ordered nodes through cell helper 8002e0c0. Recover and verify
both dependencies along with the three builders above; neither has reviewed
C/TSV coverage yet.


## Trial collision construction and published-map queries (2026-11-24)

The visibility increment was committed as `477de5a` (Codex). Five complete trial
collision bodies now have readable C. CountTrialTerrainNodes at 80050398..8005046c
/ 212, InitTrialTerrainCell at 8002e0c0..8002e430 / 880 and BuildTrialCollisionMap
at 80050b94..80050cac / 280 match exactly. BuildTrialTerrainNodes at
8005046c..80050b94 / 1,832 emits 1,792 bytes with a 40-byte frame versus retail's
32. PublishTrialCollisionMap at 8002e430..8002e680 / 592 emits the full length and
56-byte frame, with three differing register/add-immediate instructions. Both
remain behavior-checked drafts outside exact coverage.

The direct trial callers are 80049ac4 (coordinator), 80050bc0 (capacity), 80050c1c
(emission), 80050c74 (publication) and 8002e604 (cell initialization). Full trial
and three-overlay scans find no other direct callers or aligned stored pointers
for these entries; broader indirect ownership remains an open audit. The former
void TrialTerrainBuildScratch declaration is now a TerrainNode pointer. Its
address and resource lifetime are unchanged. TrialCollisionMap binds the fixed
272-byte runtime map at 800b87a0; no raw data span is promoted to source ownership.

The counter estimates capacity over all 1,024 cells. Action masks 0x30, then 0x88,
then the default contribute three, two or one records; selected signed object
flags add another. Emission instead visits sixteen eight-by-eight chunks, wraps
short chunk origins after multiplying by eight, and emits ordered slopes,
water/hazard layers, object tops and ground rectangles. Slope action bit 2 takes
precedence over bit 4. Object kind 3 can suppress ground even when the object top
is too high to emit; the 0x50 variant skips that top/kind selection. Exact action
comparisons distinguish special material and height writes from combined flags.
The full capacity, including zero-filled spare records, goes to object setup and
publication; it is not replaced by the emitted count.

Publication initializes a four-by-four map with origins -3200/-3200 and 1600-unit
cells. It consumes only each cell's contiguous matching prefix of the input node
stream, then reloads CurrentTerrain for the next destination. Cell initialization
seeds minimum/maximum to 700/-400, collects at most the original 64 local pointer
slots per tested height, and swaps nodes in place while stepping a signed-short
height by 50. Other height values can remain outside that grouping. Three
quartile starts use successive short additions and first qualifying records;
unfound starts retain zero. No general sort, overflow guard or output-count
repair is added to the recovered C.

check_trial_collision_build.py passes 128 paired capacity/emission cases,
72 cell cases and eight publication cases. Cases exercise action-mask precedence,
all rotations including the default branch, signed flag combinations, upper/lower
height bytes, wrapped/negative origins, two-byte-aligned nodes, negative counts,
all 64 local pointer slots, non-fifty-unit heights, extrema seeds, ordered-prefix
rejection and a live CurrentTerrain/node change. New bodies have separate scalar
oracles; only already verified allocator code supplies allocation/free results.

Six actual coordinator lifetimes carry flat/mixed maps and an empty final chunk
through real allocation/clear, sixteen emissions, object/trap setup, footprints,
terrain-model shading, cell grouping and publication. Each published map receives
64 uncached height queries across cell boundaries, for 384 queries total. Returns,
node/material caches and unchanged owned state agree; the same allocations are
then released with actual FreeMapObjects and vfree. Per-implementation totals are
134 capacity calls, 224 chunk emissions, 296 cell initializations, fourteen
publications, six object initializations and thirty allocations/frees. The full
256-KiB heap, guarded node/map/object/model state, ordered callbacks and returning
ABI agree in retail, rebuilt and 233 independent units (225 exact executable
units including one assembly body, plus eight drafts).

The fixture uses owned model records and layouts, not captured game assets or
ordinary-play traces. It does not claim swept probes/rays, rendered output or
ordinary play. The original unchecked 64-pointer local buffer and short-height
wrap are retained; overflowing/nonterminating malformed cases are outside these
bounded fixtures. Node-emitter frame/scheduling and publisher's three instruction
differences remain matching work.

Required check-all passes all thirteen exact images. Test passes 34 tool tests
and 238-file Python lint/format checks. Exact C is now 888 image-local functions /
448,072 text bytes / 662 units globally. Trial has 315 exact C / 127,108 text bytes /
224 units, plus unchanged 574 read-only and 108 assembly bytes. The partial trial
inventory has 345 entries: 315 exact C, one assembly and 29 complete drafts. Main
remains 479 exact C and 35 drafts; full inventories and ordinary play remain open.

Next close the node-emitter and publication gaps and connect resource/mesh,
visibility, object and collision construction in a carried trial mission setup.
The coordinator's caller at 80049ac4 supplies that next entry path. Extend actual
probe/ray evidence on generated terrain, recover the terrain-trigger variant
at 80043d00, close earlier drafts (including the 12-byte chunk gap), and continue
remaining images/modules and SDK/data/indirect ownership audits. The complete
multi-image goal stays active.


## Exact trial collision publication and terrain activation (2026-11-24)

The prior collision construction increment was committed as `4f6d4d7` (Codex).
PublishTrialCollisionMap now matches all 592 bytes at 8002e430..8002e680 and moves
from nonmatching to src. A separate integer column offset expresses the fixed
map-index bias while the short half-width/depth values govern traversal. This
closes the three instruction differences without changing ordered-prefix
partitioning, live CurrentTerrain reloads, cell ordering or count behavior.
The independent collision fixture now obtains publication from the exact source
manifest, rather than compiling a second draft copy.

The collision regression passes with 234 independently linked units: 128 paired
capacity/emission cases, 72 cell cases, eight publications and six actual map
build/free lifetimes with 384 height queries. Its previous callback totals and
complete owned heap/object/map comparisons are unchanged.

GetTerrainEffect at 80043d00..80044204 is newly recovered as exact readable C:
1,284 text bytes, its 48-byte frame, and the 64-byte dispatch table at
80012b18..80012b58 all match. Direct calls at 8001d65c, 8002257c, 80023cb0 and
80024668 connect it to existing actor controllers. A full trial/three-overlay
scan finds no further direct callers or aligned stored entry pointers; a full
indirect ownership audit remains open. TerrainEffectsDisabled is the short at
80083e38. Other actor, camera, action-array, trap and trigonometry bindings were
already established.

The trial variant preserves the shared material/index/health/actor/floor gates,
including signed counts, wrapped sloped-height ranges and the action kind returned
for unhandled cases. Kind 19 changes the death camera only for a dead focused actor
outside kinds 16/17. It has no campaign alternate-layout write. Kinds 6/7 preserve
active-state bits and attacker ownership. Arrow traps use the action's orientation
rather than actor-relative aim and initialize the direction's fourth word to one.
Spear and smoke branches retain that stack word; their arithmetic, live action
pointer reloads and cooldown semantics remain unchanged. The source does not add
activation for campaign door/rolling-object cases absent from the trial table.

check_trial_terrain_effect.py links all 227 independent executable units (226 C
and one assembly) and compares original, rebuilt and independent execution with
separate scalar state/callback expectations. It passes 868 boundary cases across
all switch cases, short gates/counts, health/focus/visibility/kind combinations,
flat/sloped height boundaries, overflow, full-width angles, signed object targets
and changes to live action/object/actor pointers at trig/sound/constructor calls.

Twenty-four trap lifetimes execute 48 real arrow/spear/smoke constructors, 4,824
actual action-update ticks and 48 collision/item releases. Repeated activation
is rejected both immediately and one tick before expiry; the first expired tick
permits the next launch. The existing item-pool, collision, SDK normalization and
bounded GTE cross-product fixtures are reused. Stack words are explicit fixture
inputs for constructors that leave them uninitialized.

Another 72 cases publish sixteen owned flat nodes, pass their actual map to
ProbeTerrain (360 height queries), activate a trap and release the resulting
item/collision. All four orientations and widths 0/450/9000 are covered, including
queries across cell boundaries. Full owned records/guards, last/current node and
material caches, probe results and returning ABI agree. The scratchpad beyond the
probe's 256-byte stack reservation stays intact. These handoffs start with owned
nodes; the separate construction fixture covers node emission/object placement.
Sound remains supplied; rendered output and ordinary play are not established.

The setup caller has now been bounded at 80049940..8004b768 / 7,720 bytes with a
136-byte frame. It encompasses mission initialization, the play loop, pause/exit
and cleanup, not just collision setup. BuildTrialTerrainModels at call 80049a00,
BuildTrialCollisionMap at 80049ac4 and DrawTrialTerrain at 80049d18 belong to that
same function. This is an inspected next-work boundary, not reviewed C coverage.
Recover its full control flow and dependencies before claiming that lifecycle.

Required check-all passes thirteen exact images. Test passes 34 tool tests and
239-file Python lint/format checks. Exact C is now 890 image-local functions /
449,948 text bytes / 664 units globally. Trial has 317 exact C / 128,984 text bytes /
226 units, 638 read-only bytes, and unchanged 108 assembly bytes. Its partial TSV
has 346 entries: 317 exact C, one assembly and 28 complete drafts. Main remains
479 exact C and 35 drafts. Full inventories, other modules and play evidence
remain open.

Next recover the complete trial mission/play-loop boundary and connect resource,
mesh, visibility, object and collision lifetimes through its actual calls.
BuildTrialTerrainNodes remains the existing 1,792-byte draft with a 40-byte frame
versus retail's 1,832/32; further matching work remains, as does the 12-byte chunk
gap. Extend generated-terrain ray/probe evidence, recover remaining images/modules,
and continue SDK/data/indirect ownership audits and ordinary-play verification.
The full multi-image goal remains active.


## Complete trial mission-loop draft and exact actor lifecycle (2026-11-24)

Starting from `b08ca93`, the entire RunTrialMission boundary at
80049940..8004b768 / 7,720 bytes now has readable C in
nonmatching/trial.exe/mission.c. The draft emits 7,692 bytes with the original
136-byte frame; its seven-entry, 28-byte dispatch table remains nonmatching.
It is a complete body rather than a setup-only split, and adds no exact C bytes.
Both direct callers at 80045570/8004559c were inspected. The latter branches on
the returned short; the former reloads the menu overlay after the mission.

The source covers resource loading, terrain/model/collision setup calls, the
theme-three texture scroll, player inventory, controls and camera initialization;
all seven objective branches; the escort introduction/approach/alignment/arrival
states; pause, held reset and manual quit; the priority-ordered time penalties
and bonuses; death/timeout/stealth/objective failure; success narration;
failure retry/back prompts; both fade stages; and final cleanup. It preserves
signed-short counters, live pointers, call order, RNG order, the missing death
gate on objective zero, and the distinction between quit and automatic terrain
effect suspension. The setup actor builder at 8004b768 is still an unrecovered
dependency; descriptive bindings for its interface do not recover its body.

Three helpers at 8004bf4c..8004c12c are exact readable C in
src/trial.exe/mission_actors.c, adding 480 text bytes. FreeTrialActorPatrols
skips the player and null patrol pointers, retains stored pointers, and reloads
ActorCount after each free. CountTrialRemainingEnemies deliberately skips
GameTick multiples of ten unless forced. It excludes actor-kind groups 10/60,
kind ed for objective zero, and nonpositive health. StopTrialActorThinking sets
the player's first handler, then clears flag 16 and replaces only the first
thinking handler on each counted actor. Other callback slots remain intact.

The reviewed mission-header prefix now reaches 20c: the caller at 8004554c..56c
establishes the one-based optional character at 208, and loop/HUD arithmetic
establishes the signed time limit in seconds at 20a. Full record ownership and
serialization remain open. The mission loop's three gp-relative timer/count/mode
fields and the existing escort field are named from their actual accesses.

check_trial_mission.py passes 330 owned helper cases, 94 complete mission-loop
scenarios over 26,356 frames, and 154 additional boundary/handoff/lifecycle cases.
Those 154 include 26 more complete returns, three executable-reset handoffs and
125 bounded entry-to-next-input checks. All seven objectives, the three mission
modes, five map themes including narration exclusions, pause/resume/quit, both
reset paths, signed height buckets, strict distance/angle gates, death-animation
waits, delayed state-nine scenes, overflow/clamping, one-event-per-frame priority,
retry button equality and live player/actor/rotation pointer replacements pass.
Returning saved registers/SP/GP, callback arguments/order, full owned records,
actor/vector guards and actual SDK RNG state agree across original, rebuilt and
independently linked C. Supplied calls clobber caller-saved registers.

The two independent units contain the full draft and the three exact helpers.
SDK formatting, clearing, direction math and RNG, plus those helpers, execute.
Resource acquisition, simulation, HUD, rendering/presentation, device work and
heap free remain supplied boundaries. The fixture has no claim of actual
resource lifetimes through the full loop, rendered pixels or ordinary play.
Earlier construction, visibility, trap and allocator fixtures retain their
separate, narrower evidence.

Required check-all passes all thirteen exact images. Test passes 34 tool tests
and 240-file Python lint/format checks. Exact C totals are now 893 image-local
functions / 450,428 text bytes / 665 units. Trial has 320 exact C / 129,464 text
bytes / 227 units, with unchanged 638 read-only bytes and 108 assembly bytes.
Its partial inventory has 350 entries: 320 exact C, one assembly and 29 complete
drafts. GAME remains 479 exact C and 35 drafts.

Next close the mission draft's instruction/table differences and recover the
complete actor-placement builder at 8004b768..8004bf4c. Connect actual resource,
mesh, visibility, object, collision and actor lifetimes through the mission entry
rather than supplying their calls. The node-emitter and 12-byte terrain-chunk
matching gaps remain. Continue generated-terrain ray evidence, other images and
modules, SDK/data/indirect ownership audits and ordinary-play verification.
The full multi-image goal stays active.


## Trial actor placement and exact packed patrol creation (2026-11-24)

Starting from `9552ea7`, the placement dependency is now fully bounded and has a
readable C body. The previously proposed 8004b768..8004bf4c span actually contains
two functions: SetupTrialMissionActors at 8004b768..8004bd3c / 1,492 bytes, and
CreateTrialActorPatrol at 8004bd3c..8004bf4c / 528 bytes. The placement draft emits
1,500 bytes with the original 80-byte frame. The patrol decoder matches exactly
with its original 56-byte frame; the direction temporary is a short. The retained
empty SetupActorInventory at 8001c440..8001c448 also matches eight bytes. Do not
substitute the main game's inventory initializer into this trial call.

Placement recovers player/home setup, unsigned cell heights and the action-400
positive-height path, pickups 90..93, actor groups, objective-specific targeting,
motion fallback, parity/height/route-selected AI policies, escort/kind exceptions,
patrol setup and the short enemy counter. The objective is cached before pad
polling. Height is cached before actor creation while coordinates/facing are
reloaded afterward. The pickup vector retains its fourth stack word. Counts are
based on the cached group even if a later callback changes actor health/kind.

The 164-byte placement record now names its count at byte three and 160 command
bytes at byte four. T2 uses packed direction and facing/wait commands rather than
T1's absolute waypoint format. Decoder allocation, scratch clearing, movement,
waits, live counts, signed placement indices and the partly unwritten sentinel
are preserved. Counts below two clear only the stored patrol pointer; nonempty
routes set index zero and step one. Existing route input consumes these records.

check_trial_placements.py passes 789 scalar patrol cases, 1,024 scalar placement
cases and 36 live-boundary cases in retail, rebuilt and independently linked C.
These cover all 256 command bytes and input kinds, all 16 objective nibbles,
placement parity, both height paths, signed-short motion results, altered created
kinds, live player/record/AI/count changes, negative and narrowed indices, and
retained actor/vector/heap/scratch bytes. The scalar decoder/placement oracle
uses only the separately reviewed heap as a component; AI policy lookup is
checked against the actual table. Supplied boundaries clobber caller-saved
registers, and returning SP/GP/saved registers are checked.

Four generated patrol lifetimes run 320 actual GetActorPatrolInput ticks and
then free their real allocations, including open reversal, closed routes and
facing waits. Another fourteen complete RunTrialMission executions / 3,167
frames cover success and failure for each objective while executing placement,
patrol decoding, AI assignment, empty inventory initialization, real heap
allocation and actual patrol cleanup. All three patrol allocations per mission
are released, retained pointers and the final allocator-marker reset are checked.
Actor construction, motion changes, weapons and pickups remain supplied, as do
the earlier resource, world simulation, HUD, device and rendering boundaries.
These are owned instruction fixtures, not ordinary play or full actor lifetimes.

Required check-all passes thirteen exact images. Test passes 34 tool tests and
241-file Python lint/format checks. The prior mission checker also passes its
330 helper, 94 complete-loop and 154 boundary/handoff cases after making its
execution boundaries configurable. Exact C now totals 895 image-local functions /
450,964 text bytes / 667 units. Trial has 322 exact C / 130,000 text bytes / 229
units; its 638 read-only bytes and 108 assembly bytes are unchanged. Its partial
TSV has 353 entries: 322 C, one assembly and thirty complete drafts. GAME remains
479 exact C and 35 drafts.

Next recover the complete trial CreateActor boundary (8001bc4c..8001c440), verify
its T2 differences against the main constructor, and carry real actor/model
creation and destruction through these mission cases. Close placement's eight-byte
matching gap, the loop's instruction/table differences, the node emitter and the
12-byte terrain-chunk gap without compiler-only scaffolding. Connect actual
resource, mesh, visibility, object and collision lifetimes through mission entry;
continue remaining images/modules, ownership audits and ordinary-play evidence.
The full multi-image goal remains active.


## Exact trial actor construction and motion setup (2026-11-24)

Starting from `3c5bce9`, the entire trial CreateActor boundary at
8001bc4c..8001c440 / 2,036 bytes matches readable C with its 128-byte frame.
Comparison with the reviewed main constructor identifies trial-specific lazy
model loading, matching-name cache propagation, dimensions for kinds 11/ed,
100-unit player-shape radii, omitted kind-68 health mutation and voice bank
16-to-8 remapping. The input vector is copied before allocation, while home.pad
and rotation later reload the caller's pad independently. The final registry
insertion reloads the signed actor count after all callbacks.

The constructor's motion dependencies are now a complete exact 2,196-byte unit:
LoadMotion, LoadTrialMenuMotion, SetupMotionRegist, SetupMotionManager,
UpdateMotion and OverlayMotion. Five reuse the verified main algorithms with
trial bindings. The interleaved menu loader frees the prior library, clears it
for negative short mode, otherwise loads/relocates demo.mot. It deliberately
leaves common registration state alone. The existing final-bone overlay behavior,
null-entry registration access, narrowing and release rules are preserved.

LoadTrialActorModel at 8001c448..8001c7c8 / 896 bytes now has a complete draft.
Its size and 128-byte frame match; nine instructions still swap s2/s3 in the
model-load/return segment. It loads TIM bundles before model data, preserves
fixed-texture actor kinds, uses the live descending texture slot, relocates
uploads and face palette/page/UV fields, and retains the original read through
an already freed temporary model. A negative slot skips the archive but does
not guard the later placement-table access. No cleanup or bounds fix was added.

check_trial_actor_setup.py passes 432 constructor cases, 85 model/texture cases,
six reset lifetimes, twenty live-boundary cases and 27 motion transitions.
Original, rebuilt and independently linked C agree on owned state, guards,
callback arguments/order, uploads, resource names, returned values and ABI.
Scalar checks cover wrapped input vectors, dimensions, cache aliases, voice
banks, weapon attachments, motion state, texture arithmetic and retained fields.
Distinct overlay keys verify the final-bone retention bug. Disc find/read and
GPU replies are supplied; file wrappers and real allocation/relocation/free,
model coordinates, SDK TIM/string/page operations, motion, AI assignment and
collision registration execute. Terminal equipment is supplied after the real
current-actor wrapper.

Fourteen complete mission runs / 3,167 frames execute the prior player-initializer
draft and all four actual constructors from mission entry, plus placement,
model/texture acquisition, motion setup, AI assignment, collision registration,
patrol creation and patrol cleanup. The initializer remains a 312-byte draft
with frame 40 versus 232; stack-vector, path and RECT arguments are compared by
contents, and unused printf arguments are excluded according to the known
format. Other argument values and complete owned memory remain compared.
World simulation, terrain/resource setup, HUD, devices/presentation and pickups
remain supplied. This does not establish pixels, ordinary play or full mission
resource ownership.

The reset path does not destroy actors/models: it sets ActorCount to zero,
restores texture slot five, clears TrackedActor and weapon header caches, and
retains actor records, pointers and heap blocks. The mission separately frees
patrol buffers and sets LastAllocation to zero. Each new mission case then
executes valloc to verify that the next allocation restores the retail arena
capacity and reuses its start. This corrects the earlier proposed destructor
boundary; it is not permission to add explicit actor/model frees.

Required check-all passes thirteen byte-exact images; test passes 34 tool tests
and 242-file Python lint/format checks. The placement and mission-loop companions
also retain their prior passing counts. Exact C totals are now 902 image-local
functions / 455,196 text bytes / 669 units. Trial has 329 C / 134,232 text bytes /
231 units, unchanged 638 read-only bytes and 108 assembly bytes. Its partial TSV
has 361 entries: 329 C, one assembly and 31 complete drafts. GAME remains
479 exact C and 35 drafts.

Next close the model-loader register differences and the initializer, placement
and full-loop matching gaps. Connect actual terrain/resource, mesh, visibility,
object and collision lifetimes through mission entry; continue the node-emitter
and 12-byte chunk differences, remaining images/modules, ownership audits and
ordinary-play verification. The full multi-image goal remains active.


## Trial mission resource lifetimes (2026-11-24)

Starting from `b2ec81c`, the new check_trial_mission_resources.py carries the
existing theme-loading, decoding, lighting, chunk/face building, collision-node
and object-placement sources into the complete RunTrialMission draft. Four
complete executions / 822 frames cover success and failure for themes zero and
three. Each begins with actual LoadTrialMapTheme, then builds all sixteen meshes
and publishes 1,025 collision nodes, creates the player and three NPCs, executes
actual terrain visibility/screen sampling each frame and reaches cleanup. The
fixture compares original, rebuilt and 61 independently linked source units,
including complete drafts without promoting them to exact coverage.

Synthetic theme CABs supply metadata and TIM bundles; real file-pack lookup and
relocation run. Mission CABs supply weapons and motion, plus actor MDL/TIM bundles
in theme three. Theme zero acquires actor resources separately. The disc trace
checks that packed entries never fall back to disc. Existing model, terrain and
actor fixture generators supply these authored resources; no game assets are
added. RTPT responses use the existing projection transport fixture while the
real sampling predicates, matrix writes, distance checks and chunk selection run.
CPU state, callback order/arguments, GTE control/input transport, uploads and ABI
agree. Final model/object drawing and world simulation remain supplied.

Entry ownership assertions distinguish 42 live theme/mesh/collision allocations
from the three live object arrays. Cleanup frees the former and deliberately
retains the latter, alongside the known actor/model retention. The collision-map
publication pointer and its cell pointers also remain stored after their node
allocation is freed. Each following valloc restores the retail arena capacity
and reuses its start. No destructor or dangling-pointer repair was invented.
The shared heap-walk helper accepts a larger explicit traversal limit because
the combined live mission exceeds its previous 64-block fixture limit; existing
callers retain that default.

The mission calls at 80049aa4 and 8004b698 identify InitMapEffects and
ClearMapEffects, respectively. Their bodies at 8002f42c and 8002f43c are each
eight-byte empty functions and now match readable C. The intervening empty body
at 8002f434 remains unnamed/unowned: no direct call or stored pointer was found
in trial.exe or its three overlays. This is not evidence for adopting a T1 name.

Required check-all passes all thirteen byte-exact images; test passes 34 tool
tests and 243-file Python formatting/lint. The shared allocator's 32 instruction
cases pass. The actor companion retains its 432 constructor, 85 model/texture,
six reset, twenty live-boundary and 27 motion cases, plus fourteen complete
missions / 3,167 frames after the shared fixture refactor.
Exact C totals are 904 image-local functions / 455,212 text bytes /
671 units; trial has 331 C / 134,248 text bytes / 233 units. Read-only and assembly
totals are unchanged. Trial's partial inventory has 363 entries: 331 exact C,
one assembly and 31 complete drafts. GAME remains 479 exact C and 35 drafts.

The model-loader experiments leave its nine register differences unchanged;
the initializer, placement, mission loop, node emitter and chunk matching gaps
remain open. Continue substantive game/engine recovery, including live world
simulation, object actions/rendering, effects/items and module loading around
these missions; finish remaining images/modules and ordinary-play verification.
The synthetic resource lifetimes establish neither pixels nor ordinary play,
and the full multi-image goal remains active.


## GAME weapon definition and model-name ownership (2026-11-24)

Starting from `b82c51e`, weapon_data.c owns the complete WeaponDefinitions table
at 80081e5c..800833e0: 153 typed 36-byte records / 5,508 bytes. Its 152 active
records form 58 consecutive kind groups; kind 0xff is a real empty group and
only the final kind -1 terminates the table. Attachment parts/slots, trail
endpoints, contact centers/radii, shared name pointers and zero-initialized
model caches retain their original order and values. The reserved halfword is
zero throughout and retains its unresolved meaning. No English weapon identity
was inferred from a numeric kind or resource name.

weapon_model_names.c supplies all 98 referenced identifiers as ordinary C
strings with their original case/spelling. Six longer names own 69 data bytes
at 800121b8..800121fd; the other 92 own 721 small-data bytes at
8008e500..8008e7d1. The following three alignment bytes in each span stay raw.
Together the two units add 6,298 initialized bytes without adding functions.
After resolving name pointers, all 153 TRIAL records at 80077b88..8007910c
match GAME's scalar fields and string identities. Trial data ownership remains
open; the independent trial linker currently rejects initialized-data units.

The equipment checker now consumes every real group through equip, refresh
and sheathe: 174 carried steps in original/rebuilt instructions and with an
independently compiled, relocated C table and name strings. Scalar expectations
check draw flags, single/dual weapon swaps, part-slot registration, contact
offset/radius/owner/flags, removal, retained slots and all owned actor/model
state. Repeated body parts retain their first slot while the last applicable
record overwrites contact geometry. Table and string bytes remain unchanged.
Actors and models are synthetic; this does not load actual weapon assets,
establish complete actor/resource integration or provide ordinary-play evidence.

Required check-all passes thirteen exact images. Test passes 34 tool tests and
243-file Python formatting/lint. Existing equipment cases retain their
192 equip/context, 240 contact/trail and 144 swap/voice results; actor setup
retains 94 bone-dimension, three cache-reset and 36 complete-actor cases.
Exact C totals remain 904 image-local functions / 455,212 text bytes / 671 units.
GAME remains 479 exact C / 35 drafts / six reviewed assembly functions.
Its five data-only units now own 6,862 initialized bytes: 6,141 data and 721
small-data bytes, alongside twelve small-data bytes in an existing text unit.
Read-only and assembly coverage are unchanged.

Continue the remaining game/engine matching gaps and actor/motion/resource data
ownership, then the SDK and indirect-call audit, other images/modules and
ordinary-play verification. The complete multi-image goal remains active.


## Campaign actor, motion and cast definitions (2026-11-24)

Starting from `77028e7`, nineteen initialized-data units now recover 22,609 bytes
in game/datamng.bin. ActorDefinitions at 800d74e4..800d812c contains 130 active
24-byte records and its sentinel. Actor model names at 800d0610..800d08a1 own
657 bytes across 78 ordinary C strings, with the following three alignment bytes
left raw. Health, weapon kind, turn rate, sight penalty, skill, shared names,
motion-registry references and initial model caches remain exactly as stored.
MapActorKinds at 800d82ac..800d8bac owns 2,304 bytes for 24 maps / three characters
/ sixteen slots, including 252 active cast references and their terminating -1
and zero tails.

Sixteen files group the 86 referenced motion registries by contiguous extent.
They contain 2,063 eight-byte records: 1,977 action-to-clip mappings and 86
sentinels, covering 1,210 distinct clip IDs. This includes the common fallback,
85 actor-specific/shared tables and the empty Seki registry. Names identify the
original model resource and first actor kind where needed; shared pointers
retain their exact identities. Fifteen extra terminator records and two other
unreferenced motion-shaped tables between these extents stay unowned. No padding
objects or invented animation assets were introduced to bridge the gaps.

check_actor_registry.py compares every actor scalar/name, pointer alias, cast,
weapon-kind reference and motion record. It compiles all nineteen data sources
together into the separate source arena and obtains their addresses through a
fixture accessor, ensuring all name/registry pointers are actually relocated.
Real SetupMotionRegist binds every table to authored clips, then binds again to
a second library location to check cache replacement without changing sentinels.
Real UpdateMotion preserves actor-specific priority, common fallback, missing
actions, part-count clamping, blend counters, tangent state and rotation wrapping.
All registered actions are selected in the first pass; a second pass rechecks
selection after cache replacement. The three implementations agree on 2,404
selections and 2,560 carried PlayMotion frames, complete owned state, callback
traces and returning ABI. The existing motion fixture supplies only matrix
publication and its documented spline COP2 arithmetic; clips are synthetic.
This establishes neither actual MDL/MOT acquisition nor ordinary play.

Shared motion helpers accept an explicit clip address and instruction budget;
existing callers retain their previous defaults. Required check-all passes all
thirteen images; test passes 34 tool tests and 244-file Python formatting/lint.
Motion regressions retain 152 selection/overlay, four registry, eight lifecycle,
six library, 152 evaluator, 110 tangent/seek and 176 playback cases. Actor resource
checks retain 120 cases, and actor setup retains 94 dimension, three reset and
36 creation cases. Module inventory remains seven reviewed entries, no extent
conflicts or gaps; 38 call and 17 data-pointer targets still require review.

The equipment selector's highlight load remains nonmatching after ordinary
conditional, narrowing and local-variable variants. No SDK type, register pin,
padding or instruction patch was used. Exact C text totals remain 904 image-local
functions / 455,212 bytes / 671 units; GAME remains 479 C and 35 drafts. The new
data brings all data-only ownership to 24 units / 29,471 initialized bytes.
Continue main game/engine matching, the remaining data-module tables and their
consumers, other images/modules, complete boundary audits and ordinary-play
verification. The full multi-image goal remains active.


## Stealth cues, weapon timing and actor loot (2026-11-24)

Starting from `099023d`, four data-only units replace another 1,302 raw bytes.
stealth_events.c owns 820 bytes at 800d7150..800d7484: twenty normal sequences,
the separate Tatsumaru map-twelve sequence and the 3x7 pointer table. Its 184
four-byte records include 163 cues and 21 final {-1, 0, 0} markers. Tatsumaru's
drawing and back styles share one sequence. The cue/control enums also humanise
ControlCurrentActorDeath without changing its instructions. Blood parameters
retain the low-six-bit body part and high-two-bit quarter-turn encoding.

weapon_motion_frames.c owns 92 bytes at 800d7484..800d74e0 for 22 clip/frame
overrides and the {-1, 0} sentinel. The following AttackDefinitions pointer
remains unowned. loot_definitions.c owns 384 bytes at 800d812c..800d82ac for 47
actor kinds plus sentinel. Signed-looking byte initializers retain the original
unsigned fixed-count encoding; positive amounts still consume RNG for 0..2*n.
actor_loot_items.c owns six small-data bytes at 8008e7e0..8008e7e6 for inventory
slots 4/5/6/10/2/8; its two following alignment bytes stay raw.

The death checker carries all 21 ordinary character/style selections and all
seven map-twelve overrides through event dispatch and collision cleanup. The
original and rebuilt instructions agree on 3,359 carried frames / 196 cues,
complete guarded actor/context/collision state, callbacks, RNG and returning
ABI. Expected state tracks voice/sound/rumble order, blood joint/yaw, weapon
context, frozen-root masks, victim focus and termination. Animation count/loop,
posed points, presentation, equipment and collision setup are supplied boundaries;
this does not claim complete motion/stealth integration or ordinary play.

Another 84 checks cover missed-frame gating and negative marker counts. The
controller tests only exact frame equality; it neither catches up skipped events
nor checks for the -1 marker. At that marker with animation count -1, it plays
victim voice zero and advances past the array. The data and named controls retain
this behavior. No sentinel guard or multi-event catch-up loop was added.

The transition checker adds 276 before/at/after cases for all 22 timing overrides
and the duration/3 fallback, covering draw/sheathe and named/unnamed weapons.
The helper checker adds 1,024 cases over all byte-sized actor kinds and four RNG
seeds, checking the 21-byte clear, initial class-dependent random item, fixed/
random quantities, RNG sequence, guards and unchanged source tables. Shared
snapshot/effect/loot expectation helpers retain the previous checker behavior.
Existing JP records also pass: 27,600 death, 18,400 transition, 4,600 floor and
13,000 loot states. The lost /tmp volume cache was reconstructed from the
verified local disc into ignored .build/disc/volume.dat for these read-only
replays; no game resource enters Git.

Required check-all passes thirteen exact images; test passes 34 tool tests and
244-file Python formatting/lint. Existing owned death cases retain
216/177/200/560/171/8, transitions retain 437/180/340/307/121, and actor helpers
retain 80/265/7/9/45. Function/text/read-only/assembly coverage is unchanged:
904 matching C functions / 455,212 text bytes / 671 units, including GAME's
479 exact C and 35 drafts. Data-only ownership is now 28 units / 30,773 bytes;
GAME small-data is 739 bytes and game/datamng.bin data is 23,905 bytes.
Continue remaining gameplay matching gaps, module data/state ownership, the SDK
and indirect-call audits, all remaining images/modules and ordinary-play
verification. The complete goal remains active.


## Exact story texture archive uploader (2026-11-24)

The stealth/loot increment was committed as `db06e7e` (Codex).
UploadStoryTextureArchive at 800d5874 now matches all 608 bytes under the unchanged
-G0 event profile. Computing each source-relative pixel/palette coordinate before
adding the destination origin resolves the four global-base register differences.
The source moves from nonmatching to src and owns its actual module span.
Nested bundle relocation, live inner/outer counts and remap flags, reverse slot
consumption, unconditional pixel/palette uploads and per-image synchronization
retain their exact instructions. No helper boundary, data layout or compiler
setting changes.

The existing resource checker now compiles this exact source independently.
All 220 archive, 288 character/object, 73 sprite/portrait/clothing-file,
108 clothing-texture and 30 callback/boundary cases pass, along with the
12-call carried sequence. Real bundle/TIM/model/heap code executes; file
acquisition and GPU calls remain supplied. These checks are not ordinary play.
Required check-all retains thirteen exact images; test passes 34 tool tests
and 244-file Python lint/format checks. The event inventory remains 39 reviewed
entries with no gaps or extent conflicts, and 86 call/46 data-pointer targets
without entries still need audit.

Exact C coverage is now 905 image-local functions / 455,820 text bytes /
672 units. The event module has 35 exact C / 19,180 bytes / 33 units and four
remaining drafts. GAME stays at 479 exact C / 35 drafts. Data and assembly
coverage are unchanged. Ordinary expression, local-lifetime and comparison
variants did not close the hurt controller's two-instruction scheduling gap,
attack initiation's eight register differences or object loading's seven
register differences; their committed drafts remain unchanged. Continue these
main game/engine gaps, remaining images/modules and ordinary-play verification.
The complete multi-image goal remains active.


## First map-building overlay recovery (2026-11-24)

Starting from `979c4b8`, trial/mapmake.bin now owns eight matching C bodies /
1,460 text bytes. The verified loader at 80045508/80045578 and entry call at
80045518 establish entry 800cd290. Code runs from 800cc3bc to 800d4038 and uses
absolute globals, with SDK calls in TRIAL.EXE; the module therefore uses -G0.
The inventory has 42 provisional entries, eight reviewed, no extent conflicts
or gaps, and 54 external call targets without entries in this module census.
The remaining 34 proposed bodies and its initialized data still need review.

PackTrialMap writes all 1,024 working cells without masking indices to six bits.
FindTrialEditorActorKind retains the one-based byte result, including one for a
missing kind and wrap at index 255. Terrain cycling reverses direction for group
mode one and bypasses that mode's height/placement gate. Counts and variant
indices remain unchecked. Application preserves live definition reads and
height-before-action writes. Cursor conversion writes X before reading row,
retaining Y/padding. Both axis rotations retain overflow and the untouched stack
padding copied with XYZ. Packed patrol traversal ignores route_count and bits
4..6, supports waiting/facing commands and leaves facing unassigned for nonpositive
steps. No clamps, default results or padding initialization were added.

The new checker compares guarded state, outputs and returning ABI across original,
rebuilt and independently linked C: eight maps / 8,192 cells, 4,683 actor-kind
cases, 32 terrain applications, 1,536 variant cycles, 96 cursor cases, 384 rotations
and 416 patrol cases. Forty-eight carried edit/pack calls retain state between
calls and execute the actual variant application helper. Actual SDK sine/cosine
run; separately seeded stack/register values expose the original uninitialized
results. The complete module image must remain unchanged. Editor controllers,
resource loading, rendering and ordinary-play validation remain open.

Required check-all passes all thirteen exact images. Test passes 34 tool tests
and 245-file Python formatting/lint. Coverage is now 913 image-local C functions /
457,280 text bytes / 680 units. GAME remains 479 exact C and 35 drafts; data and
handwritten assembly coverage are unchanged. Ordinary type, local-lifetime and
comparison variants did not close the corpse/fragment, event-command or caption
gaps; their committed drafts remain unchanged. Continue main game/engine matching
and editor camera/placement/patrol controllers, then remaining images, complete
boundary/data audits and ordinary-play evidence. The full goal remains active.


## Editor patrol validation, view and input rotation (2026-11-25)

Starting from `3bbc1cd`, three more complete mapmake functions match 584 bytes:
ValidateTrialPatrols at 800ce234 / 296, UpdateTrialEditorView at 800d3a44 / 220,
and RemapTrialEditorInput at 800d3b20 / 68. Direction decoding inside the moving
command branch reproduces validation's original scheduling. Camera updates run
the real X-then-Y vector rotations and publish the six view coordinates while
retaining roll/parent words. Input remapping retains a signed orientation index,
fifteen halfwords per row and all four direction bits as its unchecked column.
Index fifteen reads the following row's first word, including beyond row three.

CanTrialPatrolStep at 800ce35c..800ce7c0 has a complete 1,124-byte C draft.
Short height locals and unequal-height grouping recover the initial addressing
and comparison shape, but return sharing, branch targets and register differences
remain. It is excluded from exact C. The predicate checks destination obstacle
flags/classes and object definitions, then directed one/two-level ramp links.
A ramp can leave for equal-height flat ground in any direction; reverse links
are not universally symmetric. Invalid directions other than 0/1/2 select the
left neighbor, while orientation comparisons retain the original argument.
The leaf has no grid-bound check. Interactive callers check edges; validation
can traverse adjacent storage from malformed routes.

Validation skips placement zero and route command zero, ignores unused kind-255
records and wait commands, and truncates route_count at the first rejected move.
It reloads that byte throughout iteration and neither clamps to the 160-byte
route field nor clears trailing commands. The checker compares full guarded
state and every actual predicate-call coordinate, including count 255 crossing
into later records, repeated passes after truncation and the independent C draft.

All 7,737 terrain-step cases, 96 validation passes / 34,195 predicate calls,
640 input-remapping cases and 80 camera updates pass original/rebuilt/independent
C. Rotations and SDK sine/cosine execute; only final SDK view publication is
supplied. The new navigation tests leave the module image unchanged and establish
no rendering or ordinary-play result. Existing helper regressions retain all
packing, kind, variant, cursor, rotation, traversal and 48 carried-edit cases.

Required check-all passes all thirteen exact images; test passes 34 tool tests
and 246-file Python lint/format checks. Inventory retains zero extent conflicts
or gaps, 54 external call targets and no data-pointer targets without entries.
Coverage is 916 image-local exact C functions / 457,864 text bytes / 683 units. The mapmake
module has eleven exact C bodies / 2,044 bytes and one complete draft; its census
has 42 provisional entries / twelve reviewed. GAME remains 479 exact C / 35
drafts. Data and assembly coverage are unchanged. Next close the predicate's
control-flow match, recover editor camera movement and placement/patrol controllers,
and continue the remaining main game/engine drafts, images and integration work.
The full multi-image goal remains active.


## Complete editor camera and cursor controllers (2026-11-25)

Starting from `bf3c43d`, MoveTrialEditorCursor at 800d3240 / 1,024 bytes and
ControlTrialEditorCamera at 800d3640 / 1,028 now match. This completes C ownership
of the module's final ten functions, 800d3240..800d4038 / 3,576 text bytes. The
camera's reset uses signed direction times 1,024, recovering the original load
and register choices. Grouping cursor/eye/target movement before the edit-latch
and moved-state assignments reproduces all original stores and scheduling. No
compiler profile, storage layout, padding or assembly workaround changes.

Camera input requires exact chords after the mode-cycle path. New motion starts
only when yaw, pitch and zoom steps are zero; the coupled yaw step is excluded.
Quarter-turn yaw advances by 64, pitch by 75 with opposite 40-unit yaw coupling,
and zoom by 500. Reset yaw uses 128-unit steps. Pitch targets clamp to 100..1000,
zoom to 0..7500, while the accumulated short values wrap. View direction changes
at command acceptance. Completion tests run after actual view update and require
exact equality; no overshoot or nearest-target correction is introduced. A
nonzero only_when_moving argument suppresses view publication when the three
main steps are zero, even if coupled yaw changed the rotation.

Cursor movement caches current/held cardinal direction words, uses exact pressed
input or the >=11/even-tick repeat gate, and compares coordinates only with the
single relevant edge, 0 or 31. Out-of-range coordinates are not clamped. Every
move adjusts eye and target by 1,000 world units, clears the cell-edit latch,
sets moved state and optionally plays sound. Diagonal words do not move. Patrol
mode suppresses repeat-counter increments, but a retained counter >=11 can still
repeat. The live held word controls final counter reset; callbacks can alter
mode, input and moved state before those later reads.

The new checker owns the entire module plus guarded main-image state and executes
all thirteen C units independently. It passes 407 camera cases, 2,736 cursor
cases and four sound/view mutation cases. Real clamp, rotations and SDK sine/
cosine run; sound and final SDK view publication are supplied. Carried sequences
add 385 calls / 313 clamp, sound and view events through natural quarter-turn,
pitch, zoom, reset, repeat, edge and release transitions. A 64-call malformed
pitch sequence retains the original ongoing step instead of snapping.
These are instruction/state fixtures, not ordinary-input editor/play evidence.

Required check-all passes all thirteen exact images; test passes 34 tool tests
and 247-file Python lint/format checks. Navigation retains all 7,737 step cases,
96 validation passes / 34,195 calls, 640 remappings and 80 view updates. Inventory
retains no gaps/conflicts, 54 external call targets and no data-pointer targets
without entries. Exact C is now 918 image-local functions / 459,916 text bytes /
685 units. Mapmake has thirteen exact bodies / 4,096 bytes and the 1,124-byte
predicate draft; fourteen of 42 provisional entries are reviewed. Main GAME
remains 479 exact C / 35 drafts. Data and assembly coverage are unchanged.
Continue the editor tool dispatcher and complete terrain, actor-placement and
patrol-editing controllers, the remaining main game/engine matches, all other
images/modules and ordinary-play verification. The full goal remains active.


## Editor tool dispatch and actor editing (2026-11-25)

Starting from `f401481`, ControlTrialEditorTools at 800d1500 / 316 bytes and
FindFreeTrialPlacement at 800ce1ac / 64 bytes now match. The dispatcher executes
camera controls first, then terrain/actor/patrol editing and optional cursor
movement. Camera-modifier input skips the editing/cursor block without clearing
its skip flag. Exit and mode-switch tests use live state afterward, even when
the editing block was skipped. Only exact mode two inhibits those tests; every
other nonzero/non-one tool mode dispatches patrol editing. The mode toggle uses
XOR one, and the post-sound mode determines whether route validation runs.

EditTrialActors at 800d1fc8..800d276c has a complete 1,932-byte draft against
1,956 retail bytes. Placement checks terrain/object support, reuses existing
records for kind pages 00/10/90/e0/f0, or finds a free slot subject to the signed
population limit. Relocation first writes the new cell reference and then clears
the old one; when the cells alias, the reference is lost. New/relocated records
keep trailing route bytes and reset only count/first command. An inconsistent
full pool returns before palette-repeat bookkeeping, without a rejection sound.
Deletion retains protected kind pages and mission-specific exceptions, and
reads the record kind before checking the empty-cell sentinel 255. Facing changes
replace the whole first command with the wait bit and new facing. Patrol entry
uses actual packed traversal, short camera translations, view publication,
preview reset and the mode-two transition. Palette movement retains exact pressed
words, repeat threshold/parity, signed wrapping and five-column cursor limits.

FindTrialPlacementKind at 800ce1ec / 72 retail bytes has a complete 64-byte draft.
Its first 56 bytes match; the failure-return tail lacks the original redundant
short narrowing. Ordinary loop/local/return variants did not close it. Actor
editing still differs in stack reservation (40 versus 64 bytes), deletion branch/
register choices, patrol addressing and camera-expression scheduling. No padding,
register pins, instruction replacements or compiler-profile changes were added.
Both bodies remain outside exact coverage, alongside the earlier step predicate.

The owned checker runs all fifteen exact module units plus those three drafts
independently against original and rebuilt instructions. It passes 189 lookup,
542 placement, 640 deletion, 728 facing/patrol-entry, 1,280 palette-repeat and
221 dispatch/live-callback cases: 3,600 total. Five callbacks mutate input, mode,
cursor suppression or preview state. Guards cover the retained mission, working
map, adjacent storage, complete module and main-image camera/control globals.
Counts up to 255 retain cross-record traversal. Carried inputs execute 64 actual
dispatcher calls / 228 ordered events through creation, deletion, slot reuse,
palette repeat, unique-kind relocation, mode switching/validation and patrol entry.
The unrecovered patrol boundary supplies the return to actor mode before the
dispatcher exit test. Terrain/patrol editing, sound and final SDK view publication
remain supplied; camera, cursor, traversal, validation, clamp, rotations and SDK
trigonometry execute. This is not ordinary-play or rendered-editor evidence.

All thirteen images pass check-all; test passes 34 tool tests and 248-file Python
lint/format checks. Camera regressions retain 407 camera, 2,736 cursor, four live
mutations and 385 carried calls / 313 events. The provisional module inventory
now has eighteen reviewed of 42 entries, with no gaps/conflicts, 54 external call
targets and no data-pointer targets without entries. Exact C totals are 920
image-local functions / 460,296 text bytes / 687 units; mapmake contributes
fifteen bodies / 4,476 bytes. GAME remains 479 exact C and 35 drafts; data and
handwritten assembly coverage are unchanged. Next recover terrain/patrol editing,
resolve these draft matches and the remaining main game/engine drafts, then the
other images, full boundary/data audits and ordinary-play integration. The full
goal remains active.


## Exact results numbers and first-input fidelity (2026-11-25)

Starting from `7da595f`, DrawResultNumber at 800643c0..80064494 now matches
all 212 bytes. An explicit empty-string guard followed by a cursor do/while loop
recovers the original control flow under the unchanged compiler profile. The
source moves from nonmatching to src/game.exe/result_number.c and becomes an
owned GAME unit. Spaces still advance X; every other nonzero byte selects a
glyph with unsigned-character arithmetic. The global sprite and future text
remain live across submissions, and the initial texture V is restored through
the final sprite pointer.

The full RunResults draft now compiles to 3,940 versus 3,972 retail bytes.
Its rank-image slicing uses ordinary division by seven instead of an expanded
division identity, and rectangle/background clearing follows retail store order.
A new regression exposed a real first-input mismatch: the old short latch tested
only the low half of incoming S7, while retail tests all 32 bits. A separate int
previous-input latch preserves that initial caller word and receives each newly
narrowed pad value after the decision. The pinned compiled draft retains S7 for
this state; no initialization, register pin, padding or instruction patch is used.
The routine remains a complete nonmatching draft, with register, instruction and
scheduling differences still unresolved.

All 600 existing JP score/record/reward records, 28 complete framebuffer/resource/
input cases and 22 glyph/coordinate/live-pointer cases pass original, rebuilt and
independently linked source. The eight added complete calls cover four nonzero
incoming words with zero low halves on both drawing pages, and a supplied pad
word with high bits set verifies subsequent signed-short narrowing. The prior
source fails the new ordered-call comparison. Device/file/allocation boundaries
remain supplied; these checks add no ordinary-play or displayed-frame evidence.

Required check-all passes all thirteen exact images. Test passes 34 tool tests
and 248-file Python lint/format checks. GAME now has 480 exact C bodies / 273,884
text bytes / 360 units and 34 complete drafts. Overall exact C is 921 image-local
functions / 460,508 text bytes / 688 units. Data and handwritten assembly totals
are unchanged. The main census still reviews 520 game boundaries; 449 SDK
proposals, the existing SystemOut extent disagreement, 36 unclassified call
targets and 329 data-pointer targets remain audit work. Next continue the main
results, mission preparation, actor and engine matches, then the remaining
images/modules, data/boundary audits and ordinary-play integration. The complete
multi-image goal remains active.


## Mission-map and exploration data ownership (2026-11-25)

Starting from `830b49e`, two new GAME data units recover 456 initialized bytes.
The 440-byte span at 80083d44..80083efc contains the six marker pointers, six
colors, 24 signed scales, 31 eight-byte layer records and 24 layer pointers.
The separate 16-byte span at 80084018 owns the seven reveal-command masks and
its -1 entry. All bytes and pointers match ordinary C initializers under the
unchanged pinned compiler profile. Function/text counts are unchanged.

Map coordinates divide world components by ten, subtract signed X/Z anchors,
multiply by the map's signed scale, then arithmetic-shift by sixteen before
applying the packed pixel origin. A layer's Y is a strict lower bound: equality
advances to the following record. Map four owns six layers; map twenty-two owns
three. All other maps have one. Map seven retains zero scale. Identical records
for maps zero/seventeen and two/three remain separate, preserving pointer identity
and contiguous traversal. The common -32760 floor is an ordinary comparison
value, not a terminating marker; neither renderer nor updater bounds its search.
The reveal routine likewise keeps indexing after the -1 command entry.

The new checker independently links the real UpdateItems body with relocated
C tables, verifies every relocated pointer and owns the complete table plus
neighboring guards. All 636 cases across 24 maps, 31 layers, signed coordinate
wrap, clamping, yaw and strict/truncating height boundaries pass original,
rebuilt and independently linked source. Another 72 carried updates cross the
six/three-layer maps in both directions while preserving earlier explored cells.
The existing scalar oracle now accepts an explicit fixture layer limit; its
four-layer default and all previous callers retain their prior behavior. The
new fixture permits all 31 records without changing the game's unbounded search.
Empty item lists, disabled held models and disabled aiming isolate exploration;
actual updater/movement/SDK arithmetic runs. These are authored CPU fixtures,
not ordinary-input routes, displayed maps or whole-mission verification.

Renderer regressions retain 165 map/layer/marker, 55 arithmetic/alias, 274 reveal/
tick, six live callback and three bounded unterminated-search cases, plus 22
carried reveal-command calls. Item regressions retain 542 update and eighteen
held-model lifecycle cases. All thirteen images pass check-all; test passes
34 tool tests and 249-file Python lint/format checks. GAME owns 6,597 data bytes
plus the unchanged 739 small-data bytes; data-only units across images now own
31,229 initialized bytes in thirty units. Exact text remains 921 image-local
functions / 460,508 bytes / 688 units, including 480 GAME functions / 34 drafts.
Assembly and ordinary-play coverage are unchanged.

Additional ordinary source forms did not resolve attack initiation's eight
register differences or mission preparation's five epilogue differences.
Assigning the event inside its effect test and splitting previous-map/character
symbols do not close those gaps. Regrouping mission-map screen-origin arithmetic
reduced differing words from 123 to 111 while retaining 2,084 bytes, but did not
match; the committed renderer draft is unchanged. Keep those analyses in ignored
.build/main-engine-next-20261125. Continue main game/engine matches and remaining
source data, then the other images/modules, full audits and ordinary-play work.
The complete goal remains active.


## Mission item unlock tables and persistent collection (2026-11-25)

Starting from `965bda8`, mission_item_data.c owns the 168 initialized bytes at
80083f70..80084018: 24 four-byte pickup records and 24 three-character selection
rows. Ordinary C initializers reproduce the complete span exactly. Every pickup
record is used by the table or the extra map-13/Tatsumaru placement. The table
contains 37 primary selections; the extra placement is checked independently.
Coordinates retain their unsigned byte bias and cell-center conversion, saved
stock 255 remains the locked-item gate, and selection value 127 skips a primary
spawn. No new bounds check, sentinel reinterpretation or gameplay change is made.

The new fixture links the actual placement body and tables at independent
addresses, along with independently linked construction/collection functions.
Its original table location is overwritten with inactive selections so surviving
retail data cannot satisfy source-table checks. All 440 placement cases pass:
every map/character with stock 0/254/255 and present/missing terrain, plus the
map-13 primary/extra ownership combinations. All 72 map/character lifecycles
pass 326 carried calls through spawn, player collection, respawn suppression,
pool reset and another suppression check. Complete owned state, table guards,
ordered callbacks and returning ABI agree with retail and rebuilt instructions.
Real item/collision ownership, contact iteration, stock/inventory changes,
notification and selection refresh execute; terrain, model drawing, actions,
selection and sound remain supplied. This is authored CPU evidence, not ordinary
play or rendered pickups.

Existing unlock regressions retain 118 construction, 233 mission-placement,
233 collection cases and 44 lifecycle steps. The scalar oracle accepts optional
table addresses while retaining its original defaults. Required check-all passes
all thirteen images; test passes 34 tool tests and 250-file Python lint/format.
GAME now owns 6,765 data bytes plus 739 small-data bytes. Data-only ownership is
31 units / 31,397 initialized bytes across images. Exact text remains 921
image-local functions / 460,508 bytes / 688 units, including 480 GAME functions
and 34 complete nonmatching drafts. Assembly and ordinary-play coverage are
unchanged.

Fresh shuriken/kunai/poison-dart controller matches retain 28/14/12 differing
words, all frame or stack-offset choices around an unexplained eight-byte
interval. Natural projection scopes and inline helpers did not close the gaps.
T1's afterimage paths use different projection calls and do not justify adding
unused T2 storage; no padding, register pin or compiler exception is introduced.
The equipment selector still differs only in its highlight immediate. Continue
main game/engine matching and remaining source data, then other executable/module
recovery, complete boundary/SDK audits and ordinary-play integration. The full
goal remains active.


## Editor terrain-placement rules and carried painting (2026-11-25)

Starting from `eccf09a`, CanPlaceTrialTerrain at 800d2de0..800d3240 now has a
complete readable C draft. It compiles to 1,112 of the retail 1,120 bytes and
remains outside exact coverage. Four genuine neighbor pointers occupy its local
array. Boundary checks suppress neighbors only at exactly zero or 31; unchecked
coordinates and signed group/object indices are preserved. The six explicit
placement categories retain their separate occupancy, neighbor-mask, height and
object rules. Special object flags bypass the ordinary occupancy/height gate;
default placement accepts an empty cell before testing the retained brush.
The newly established group field is named kind in both draft and exact source.

All 5,845 scalar/state cases pass retail, rebuilt and independently linked C,
without supplied leaf callees. Cases isolate each direction and action bit,
source versus destination heights, exact and malformed edges, short argument
narrowing and signed table indices. Complete owned maps, brush, definition/group
records and neighboring guards remain unchanged. Another 64 carried calls run
the actual raw EditTrialTerrain painting branch with independently linked
placement and variant-application bodies: 37 accepted edits, 27 rejections and
164 ordered events agree, with only sound supplied. Previous cell changes feed
later calls. This checks integration with that retail branch; it does not recover
the full terrain editor or establish ordinary editor play.

The existing editor regression passes eight maps, 4,683 actor-kind, 1,568 terrain,
96 cursor, 384 rotation, 416 patrol cases and 48 carried edit/pack calls. All
thirteen images pass check-all; test passes 34 tool tests and 251-file Python
lint/format. The module inventory has nineteen reviewed bodies out of 42
provisional entries, with no overlaps or gaps: fifteen exact functions and four
complete drafts. Exact text remains 921 image-local functions / 460,508 bytes /
688 units, including 480 GAME functions and 34 main drafts. Data, assembly and
ordinary-play coverage are unchanged.

Fresh corpse-reaction initializer/phase-cache forms do not remove its 22
register differences; no speculative source change is incorporated. Natural
terrain-predicate loop, mask and return forms also remain nonmatching. Continue
the main game/engine matches and remaining source/data ownership; the editor's
enclosing terrain and patrol controllers remain raw alongside its rendering and
resource paths. Complete image/boundary audits and ordinary-play evidence remain
required. The multi-image goal is active.


## Campaign sequence data and mission objectives (2026-11-25)

Starting from `a7f2932`, campaign_data.c owns 4,210 exact initialized bytes at
80084b2c..80085b9e: 259 sixteen-byte sequence records followed by three rows of
eleven signed mission starts. The following two alignment bytes remain raw.
Named phase/objective constants and parameter comments document reach regions,
unseen conditions, weakened/defeated actor kinds and kill requirements without
changing existing function bodies. The final zero record is preserved without
inventing a terminating scan. Tatsumaru's four -1 starts retain their signed
values. Initial entry zero remains executable even though zero links have the
phase/failure exit meaning.

Progression retains every explicit link, including 71->256->72, 146->252->147,
130->255->131 and 156->257->157, plus the shared terminal movies. Array order is
not substituted for these links. Existing retry/preparation scans remain their
separate linear searches. All 56 gameplay records retain their exact objective
parameters and 28 nonzero failure links remain in the complete table.

The new checker links the real campaign and mission routines with relocated C
tables, overwriting the original table location during independent runs. Full
tables and guards are checked, including unused rows. All 6,216 transition cases
cover every record, each character, success/skip/retry/reset replies and both
save modes. Another 232 complete routing checks run from all 29 valid mission
starts with skip, one failure/retry and save combinations: 9,832 carried phases
and 20,420 ordered events agree. These execute routing with phase handlers,
pack acquisition and executable handoff supplied; they are not played missions.

Another 112 mission checks execute both pending and completed conditions for
every gameplay record. Objective/outcome publication and all selected targets
are independently checked, including record 147's three actors; complete owned
memory and 77,639 ordered events agree. Real mission control, SDK formatting,
clearing, TIM parsing and direction arithmetic execute, while resource/actor/
presentation boundaries remain supplied. Pending probes stop before the second
condition evaluation; successful probes run through countdown and cleanup.
This establishes CPU/source-data fidelity, not ordinary campaign play.

Campaign regressions retain 399 transitions, 37 module-wrapper cases and all
483 saved routes. Mission regressions retain 346 lifecycle/pause/reset cases,
1,200 music/radar cases, 240 population records, 1,800 objective records across
19,944 condition/countdown steps and 600 carried-state/time exits. All thirteen
images pass check-all; test passes 34 tool tests and 252-file Python lint/format.
The shared campaign oracle accepts relocated table addresses and a longer
fixture sequence budget; its existing addresses and 64-step default are unchanged.

GAME owns 10,975 data bytes plus 739 small-data bytes. Data-only ownership is
32 units / 35,607 initialized bytes across images, including ten GAME units /
11,702 bytes. Exact text remains 921 image-local functions / 460,508 bytes /
688 units, including 480 GAME functions and 34 complete nonmatching drafts.
Assembly and ordinary-play coverage are unchanged. Continue the remaining main
game/engine matches and data ownership, other images/modules, complete SDK/
boundary audits and ordinary-play integration. The full goal remains active.


## Complete matching terrain editor (2026-11-25)

Starting from `f33d0ff`, EditTrialTerrain at 800d163c..800d1fc8 now has complete
readable C matching all 2,444 retail bytes. This recovers terrain/object rotation,
variant cycling, palette selection/repeat, placement and removal. The original
paint path selects its variant group from the model just copied into the cell;
using that destination value preserves the original loads and instruction order
without register pins, padding or compiler exceptions.

The controller retains exact button chords and priority, signed-short palette
and repeat wrapping, full signed category versus narrowed tile selection, and
separate terrain/object layers. Cycling leaves brush action unchanged; repeated
painting omits the model-identity check. Object edits retain both terrain-change
and repeated-paint flags. Ground erase sounds before clearing the cell, and the
final repeat update reloads held input/counter state after sound. The shared
object definition now exposes its proven halfword palette copy and low-byte
collision height through an unchanged four-byte union layout. Three editor
globals are named using their renderer/initializer consumers; preview byte nine
remains semantically unresolved.

The independent-source checker executes all sixteen exact module units plus
the placement-predicate draft. Only sound is supplied. All 3,732 state cases,
sixteen signed/narrowed palette cases and five live sound mutations pass against
retail and rebuilt code, with full owned state, guards, ordered calls and ABI
checked. A 128-edit sequence carries state through eight real pack calls:
136 calls / 218 events agree. Actual placement, variant cycling/application and
packing execute; these are authored CPU/source checks, not rendered-map or
ordinary editor play evidence.

Placement regressions retain 5,845 cases and 64 carried calls / 164 events;
editor helpers retain eight maps, 4,683 actor-kind, 1,568 terrain, 96 cursor,
384 rotation, 416 patrol cases and 48 carried edit/pack calls. Collision
regressions check the shared field with 241 independent units: 128 node,
72 cell, eight publication cases, six map builds/cleanups and 384 queries.
All thirteen images pass check-all; test passes 34 tool tests and 253-file
Python lint/format. The module census reviews twenty of 42 provisional entries
with no gaps or conflicting extents; 54 external/internal call targets still
need classification.

The module now owns sixteen exact C bodies / 6,920 text bytes and four complete
nonmatching drafts. Global exact C is 922 image-local functions / 462,952 text
bytes / 689 units. GAME remains 480 matching C functions / 273,884 text bytes
and 34 complete drafts. Data-only ownership remains 32 units / 35,607 initialized
bytes. Assembly and ordinary-play evidence are unchanged. Continue main game/
engine matching and source-data ownership, then remaining editor/patrol/resource
and other executable/module recovery. Full boundary/SDK audits and ordinary-
play integration remain open; the multi-image goal is active.


## Main input mapping and actor command data (2026-11-25)

Starting from `c376a44`, two GAME.EXE data units now recover 480 exact initialized
bytes: four physical-button mappings at 80081454..80081544 and three five-record
actor command tables at 80083410..80083500. Every mapping retains its fourteen
physical/logical mask pairs and zero sentinel. Commands retain sixteen-byte
records, newest-first inputs, zero input termination, command -1 table endings
and the final jumping table's two unused zero records. T1's different encoding
and variable command format are comparison context only; no T1 identity or data
is assumed.

The new checker independently compiles both tables and their actual packet,
pad/history, recognition/injection, AI wrapper and ready-controller consumers.
The original table locations are poisoned during source runs. All 808 mapping/
analog cases, 155 recognition/injection cases, 200 carried sequences / 4,000
input ticks and twenty ready-controller cases pass with complete owned state,
guards and returning ABI checked. Only SDK transport and the ready status gate
are supplied. Existing memcpy/memset and all intervening input code execute.
The cases preserve command priority, one-word recognition consumption, the
ready controller consuming then rejecting 0607, AI using the jumping table only
for 0910, release requirements for repeated equal presses, and age-eight expiry.
These are authored CPU/source-data checks, not ordinary-play or device evidence.

Pad regressions retain 342 port, 517 input, eight history, 31 vibration and seven
lifecycle cases plus recognition/injection. Standing/status retain 1,175/2,435
cases; crouch/carry/wall-entry retain 1,283/312/441 plus 100 vector and forty pickup
cases. All thirteen images pass check-all; test passes 34 tool tests and
254-file Python lint/format.

GAME now owns 11,455 initialized data bytes plus 739 small-data bytes. Data-only
ownership is 34 units / 36,087 initialized bytes across images, including twelve
GAME units / 12,182 bytes. Exact text remains 922 image-local functions /
462,952 bytes / 689 units, including 480 GAME functions and 34 complete main
drafts. Assembly and ordinary-play evidence are unchanged. Matching raw copies
of these tables were found in TRIAL.EXE, but their source-data ownership remains
open because its independent-source fixture currently rejects data-only units.
Do not add the trial manifests without providing those data fixtures.

The shared 33-row spline basis was also inspected in main/trial and remains an
unowned engine-data candidate. Continue main game/engine source and matching,
then other images/modules and full boundary/SDK/data and ordinary-play audits.
The complete multi-image goal remains active.


## Main animation spline data and typed coefficients (2026-11-25)

Starting from `500bbcf`, spline_basis.c owns all 264 initialized bytes at
80081d54..80081e5c. Its 33 four-halfword rows include both endpoints and preserve
individual truncation: some position-weight pairs sum to 4095. All 132 signed
coefficients agree with independently evaluated Hermite cubics. The four named
SplineBasisRow fields replace a misleading vector/pad representation without
changing layout or instructions. The 32/33 constants now have shared names in
main and story interpolation; the separate handwritten evaluator remains exact.
Its split GTE MAC and CPU end-tangent arithmetic is unchanged.

The new fixture links the table and actual motion/selection/overlay C at
independent addresses, poisons the original coefficients and checks table guards
after every call. All 152 evaluator, 110 tangent/seek and 176 playback cases pass.
Another 796 carried seeks traverse every fraction forward/backward in adjacent
intervals, retaining signed-byte interval wrap, key cursor updates and the
out-of-duration early exit. Complete key/control/output buffers, output padding
and ABI agree. All 1,191 JP clips / 13,213 saved pose states also pass independently
linked C, with the original table poisoned. The existing bounded COP2 and matrix-
publication hooks remain supplied; these are source/CPU records, not ordinary
play or rendered-animation evidence.

Story regressions retain 1,754 tangent, 4,320 interpolation and 860 caller cases.
All thirteen images pass check-all; test passes 34 tool tests and 255-file Python
lint/format. GAME owns 11,719 initialized data bytes plus 739 small-data bytes.
Data-only ownership is 35 units / 36,351 initialized bytes across images,
including thirteen GAME units / 12,446 bytes. Exact text remains 922 image-local
functions / 462,952 bytes / 689 units, including 480 GAME functions and 34 main
drafts. Assembly and ordinary-play coverage are unchanged.

The equal TRIAL spline table remains raw data pending explicit independent-data
fixture support. Continue remaining main game/engine matches and data ownership,
then other executable/module recovery and full boundary/SDK and ordinary-play
integration. The complete multi-image goal remains active.


## Main camera data and independent consumer checks (2026-11-25)

Starting from `344a00b`, camera_data.c owns 2,788 exact initialized bytes at
80084028..80084b0c: 44 standard poses, five idle and 32 ready mode selectors,
28 stealth poses and 21 character-specific origins. Existing types retain all
vector pads and 32-bit mode entries. The following mutable smoothing descriptors
remain outside this data unit. T1 names are comparison context; table extents and
semantics are verified against T2 instructions, callers and the original image.

The source retains the five-entry idle table immediately before ready data;
idle's mask still permits reads into that next array. Stealth keeps the signed
character check, action mask, preferred coin, randomized seven-row search and
fallback. Duplicate/zero rows and physical adjacency are preserved without new
bounds checks or invented sentinel interpretation.

The new fixture links data with the actual stealth selector and complete endpoint/
dispatcher drafts at independent addresses, then poisons the original tables.
All 976 endpoint cases verify actual SDK matrix/transformation code against scalar
fixed-point expectations, including untouched VECTOR pads. Another 1,024 dispatch
cases and 288 carried updates check idle/ready masks, both weapon states, view
accumulation and previous-mode behavior. All 568 stealth cases check real endpoint
transforms, ordered clip inputs, RNG and final pose selection, including negative
character indexing within the owned span. Complete owned state, guards and ABI
agree for retail, rebuilt and independently linked C.

Terrain pitch/height, posed model roots, clip replies, placement and view/color
publication are supplied boundaries. Clip observes defined XYZ values; the
separate strict whole-camera draft replay still has its documented 148 ray-pad
discrepancies. Those failures remain open, and neither draft becomes matching.
These are authored CPU/source-data checks, not ordinary or rendered camera play.

Camera regressions retain 72 pitch, 267 wall-push, 416 actual-math smoothing,
283 supplied-math smoothing, three overflow traps, 232 mode/alias, 790 clipping,
832 selection and 112 initialization cases. All 5,520 existing JP camera records
pass retail/rebuilt and independent initialization C with real terrain/SDK math.
All thirteen images pass check-all; test passes 34 tool tests and 256-file Python
lint/format.

GAME owns 14,507 initialized data bytes plus 739 small-data bytes. Data-only
ownership is 36 units / 39,139 initialized bytes across images, including fourteen
GAME units / 15,234 bytes. Exact text remains 922 image-local functions / 462,952
bytes / 689 units, including 480 GAME functions and 34 complete main drafts.
Assembly and ordinary-play coverage are unchanged.

The hurt/caltrop matching review did not justify changing types or forcing compiler
reloads; the caltrop constructor remains 836 compiled versus 844 retail bytes.
Continue the remaining main game/engine matches and data ownership, then other
executable/module recovery. Main SDK/indirect-call and all-image boundary audits,
remaining editor bodies, TRIAL data-fixture support and ordinary-play integration
remain open. The full multi-image goal is active.


## Complete patrol editing and runtime route handoff (2026-11-25)

Starting from `6ec5a96`, EditTrialPatrol at 800d276c..800d2de0 now matches all
1,652 bytes as readable scalar C. The actual tool-dispatch caller and retained
placement data establish its role. T1's patrol editor supplies comparison context,
but T2 uses packed command bytes and its own 3D camera and input paths.

The source retains turn-before-step movement, terrain rejection, wait growth and
shortening, undo, capacity refusal and actor-mode return. Movement, facing, wait
count and stationary bits keep their separate updates. Both camera offsets
narrow to signed shorts before either vector changes. Equality-only map edges,
unchecked placement/count access, count-zero's preceding-byte read and live
callback reloads remain unchanged. No padding, register pins or compiler/profile
exceptions are added.

The new fixture executes the complete editor through original, rebuilt and
independently linked C, including actual actor entry, cursor/camera helpers,
terrain-step predicate and route traversal. All 3,880 command/edge/capacity cases,
29 callback/narrowed-return cases and 347 carried dispatcher calls / 1,392 ordered
events pass with complete owned state, guards and returning ABI checked. Sound
and final SDK view publication are supplied.

Five saved route byte arrays then pass actual allocation, runtime route decoding,
2,560 AI ticks and cleanup. The reused route-lifetime fixture supplies actor
positions/yaw at each waypoint arrival and suppresses an unrelated random idle
action. It preserves open/closed traversal, waiting and the stale pointer after
freeing. These checks connect actual editor outputs to runtime consumers; they
do not establish navigation physics, rendering or ordinary editor/gameplay.

Actor-editor regressions retain 3,600 cases and 64 carried calls / 228 events;
navigation retains 7,737 terrain-step cases, 96 validation passes / 34,195 predicate
calls, 640 remapping and 80 camera cases. Placement regressions retain 789 packed
patrol, 1,024 placement and 36 live-boundary cases, four route lifetimes / 320 AI
ticks and fourteen complete mission returns / 3,167 frames.

All thirteen images pass check-all; test passes 34 tool tests and 257-file Python
lint/format. Generated code, image payloads and fixture outputs remain ignored.

The map-building inventory is still provisional: 42 entries / 21 reviewed,
seventeen matching C bodies / 8,572 text bytes and four complete drafts. It has no
conflicting extents or gaps, but 54 call targets lack local entries. Across all
images, exact C is 923 image-local functions / 464,604 text bytes / 690 units.
GAME remains 480 exact functions and 34 complete drafts. Data, handwritten
assembly and ordinary-play coverage are unchanged.

Continue main game/engine matching and source data ownership, followed by the
remaining editor loop/resource/rendering paths and other executables/modules.
Main SDK/indirect-call and all-image boundary audits, TRIAL data-fixture support
and ordinary-play integration remain open. The complete multi-image goal is active.


## Main map-engine data and independent consumers (2026-11-25)

Starting from `cd7a120`, map_data.c owns all 980 initialized bytes at
80083950..80083d24: 24 rendering settings, 24 paired texture/palette-animation
rows, nine story-region overrides and eight directional visibility windows.
The existing consumers establish the record widths and meanings; the PC sibling
corroborates the JP stage-table base and sky/backdrop flags. No T2 debug symbols
or unverified T1 identity is claimed.

Named flags describe cell retention, sky/backdrop loading and sky rotation.
MapTextureAnimation replaces the unnamed four-halfword rows with a target CLUT
row and three source CLUT rows, preserving the eight-byte layout and all matching
instructions. The source retains duplicate/zero rows, disabled -1 targets, exact
colors/distances, story resource/target selectors and paired equal view windows.
There are no new bounds checks or changes to animation order/timing, map-four
streaming underflow, color narrowing or story-bound arithmetic.

The new checker independently compiles the data with each of seven actual
consumers. Source machines reject every CPU read from the retail table span;
an intentional original-table load verifies that guard before the cases run.
The entire relocated payload and its guards are checked after every returning
call, alongside the existing owned-memory, ordered-call and ABI expectations.
All 65 authored rows receive independent-source reads.

All 360 texture-resource, 960 drawing, 384 view-window, 144 mission-loading,
210 story-loading/override, 144 streaming and 24 animation-row cases pass original,
rebuilt and independent C. The thirteen enabled animation rows also pass 1,664
carried texture/palette updates with actual pool allocation and SDK move packets.
File acquisition, loader allocation/object initialization and animation setup,
final drawing/projection/view publication and device calls are supplied boundaries.
Animation setup is exercised separately. These 2,226 cases and 1,664 updates do
not establish physical disc transport, rendered maps or ordinary play.

Existing regressions retain 120 model setup/rebase, two storage reset, 144 release,
109 cache and 96 animation cases plus 100 animation ticks; 444 resource-selection,
30 mission-loading, 80 story-loading, 352 drawing/four cleanup and 213 culling
cases also pass. Streaming retains 171 cases, fourteen actual file lifecycle ticks
and three XA handoffs. The two complete rendering/story-loading drafts still
compile to 1,736/4,792 bytes against retail's 1,744/4,868 and remain nonmatching.

Required check-all passes all thirteen images; test passes 34 tool tests and
258-file Python lint/format. No binary, asset or generated fixture output is committed.

GAME initialized data is now 15,487 bytes, alongside unchanged 739 small-data
bytes. Data-only ownership is 37 units / 40,119 initialized bytes across images,
including fifteen GAME units / 16,214 bytes. Exact text remains 923 image-local
functions / 464,604 bytes / 690 units, including 480 GAME functions and 34 complete
main drafts. Handwritten assembly and ordinary-play coverage are unchanged.

Continue main game/engine matching and remaining source data, the SDK/indirect-call
and all-image boundary audits, other executable/module recovery and ordinary-play
integration. The full multi-image goal remains active.


## Matching trial model-color effect (2026-11-25)

Starting from `d3ac6cb`, SetModelColorEffect at 800182e4..800183ec now matches
all 264 trial bytes. The indexed traversal retains the first-bank store/reload
before writing bank two and resolves the four constant/address setup differences
of the pointer-loop draft. The unchanged compiler profile emits the original
signed loop comparison. No padding, forced registers or instruction edits are used.

The implementation shares src/shared/model_color_effect.inc with the existing
260-byte main function, which remains exact. Trial adds 32 to blue modulo 256
and substitutes 255 for a wrapped zero; main retains its cap at 247. Both retain
red/green, clear the high byte, duplicate the transformed first bank and preserve
the current-bank pointer. An identical mode request does nothing. Changing to
another nonzero mode replaces the backup with the current tables before applying
the effect again; disabling restores that latest backup. Full-width negative modes
are not narrowed. The actual callers are camera freeze/underwater updates and
camera initialization, whose separate matching status is unchanged.

The model checker now independently links the main effect as well as the existing
color-loading draft. Both image suites carry 24 mode requests across all 256 blue
values, initially unequal banks, varied red/green/high bytes and distinct backup
contents. Full tables, backups, surrounding guards, mode and the retained current
pointer agree after every call. These checks include repeated requests, signed
mode extremes, ten successive nonzero changes and restoration. Trial retains its
returning-register ABI checks. Its entire suite passes 357 cases/operations;
main retains thirteen color, eighteen coordinate and sixteen model lifecycle cases
in addition to the 24 new carried calls. Projection/drawing boundaries in the
broader trial suite remain supplied. This is CPU/source evidence, not rendered
underwater colors or ordinary play.

Required check-all passes all thirteen images; test passes 34 tool tests and
258-file Python lint/format. The trial effect leaves the nonmatching directory;
the separate color-table initializer remains 292 bytes against retail's 308.
Main fragment-constructor probes did not close its thirty differing words and
were not adopted. The main physics/attack and other documented gaps remain open.
Ignored probe and verification logs are under .build/fragment-match-20261125.

Exact C is now 924 image-local functions / 464,868 text bytes / 691 units.
Trial has 332 matching functions / 134,512 bytes / 234 units, thirty complete
drafts and one separately counted assembly function among 363 reviewed entries.
Main stays at 480 matching C functions and 34 complete drafts. Data ownership,
assembly and ordinary-play coverage are unchanged. Continue main game/engine
matching, complete trial/editor and other-image recovery, remaining data/SDK/
indirect-call audits and ordinary-play integration. The full goal remains active.


## Shared trial actor controls (2026-11-25)

Starting from `d8b47c8`, six newly reviewed trial functions add 7,192 matching
text bytes and 284 switch-table bytes: UpdateCurrentActorStatus (916),
IsActorStealthVulnerable (108), StartCurrentActorItem (532),
ControlCurrentActorNormal (1,464), ControlCurrentActorReady (2,648) and
ControlCurrentActorCrouch (1,524). Their full boundaries and callers are recorded
in reference/trial-functions.tsv and SOURCES.md. The three controllers are the
first entries in the retail actor-state handler table at 8007922c.

Six shared implementations retain the exact existing GAME variants. Trial omits
the player poison-death streaming guard, permits E0/F0 stealth families, accepts
only items 0/4/5/12 and refunds unsupported items without the main item-20 sound.
The normal/ready controllers omit campaign secrets and map-specific random
footsteps; kind two still blocks action 701, but kind zero's sequence restriction
is absent. Crouch omits corpse looting and the steep-slope stop while retaining
the forward terrain/water-edge probe. The ready recovery label follows the
trial control-flow layout without removing the actual recovery call. No frame
padding, forced registers, compiler-option change or instruction replacement is
used. Main's six corresponding bodies remain byte-identical.

tools/check_trial_actor_controls.py passes 7,793 owned cases and 195 carried
state-dispatch ticks against retail, rebuilt and independently linked C with
relocated switch tables. Coverage includes all 256 stealth kinds, status priority,
signed health wrap, RNG consumption, death calls, item refunds/overlay failure,
actual command tables, signed turns/yaw wrap, input priority, ledge restoration,
surface sounds, guard/dash/carry recovery, crouch water-edge stops and root
commits. Full actor/model/clip/position/state buffers, ordered calls, guards and
returning ABI agree. Three carried sequences execute real pad history and the
retail handler table across states zero/one/two, ending in actual item entry and
consumption. Terrain/ledge replies, motion selection and timing, posed roots,
collision-free positions, attack/jump/carry requests and presentation are supplied;
these are CPU/source checks, not ordinary-play or navigation-physics evidence.

Main regressions pass 1,175 standing, 2,435 status, 1,283 crouch, 312 carry,
441 wall-entry, 140 vector/pickup, 3,072 consumption/refund, 1,764 item-entry,
2,048 stealth and 408 damage cases. The existing trial actor suite retains all
892 cases. Required check-all passes all thirteen images; test passes 34 tool
tests and 259-file Python lint/format. No assets or generated outputs are committed.

Exact C is now 930 image-local functions / 472,060 text bytes / 697 units.
Trial has 338 matching functions / 141,704 bytes / 240 units and 922 read-only
bytes; its partial census has 369 entries, including thirty complete drafts and
one separately counted assembly function. Main remains at 480 matching C and
34 complete drafts. Data-only ownership, assembly and ordinary-play totals are
unchanged. Main mission-actor/file-loader/projectile frame probes did not justify
new source and were not adopted.

Continue the main physics/attack and other documented matching gaps. Additional
trial engine work remains in the raw swimming (80026048), transition (80028244),
item (80028c28), attack (80029804), hurt (8002ad28) and death (8002b690)
controllers; existing main bodies are candidates to verify against trial callers
and data. The complete trial boundary census, remaining executable/module and
data/SDK/indirect-call audits, and ordinary-play integration remain open. The full
multi-image goal remains active.

## Trial swimming, transitions, item actions and death (2026-11-25)

Starting from `1d14486`, four complete state controllers now match: swimming
at 80026048 / 7,108 bytes, transitions at 80028244 / 2,532, item actions at
80028c28 / 3,036 and death at 8002b690 / 3,780. They share the existing main
implementations through src/shared/actor_swimming.inc, actor_transitions.inc,
actor_item.inc and actor_death.inc. All four main bodies remain exact.
Six additional eight-byte retail trial entries are recovered: empty floor
alignment and zero-return healing potion, antidote, healing rice, breath restore
and mine placement. These are verified original disabled behavior, not replacement
scaffolds. Total addition is ten functions / 16,504 text bytes / seven units,
plus 420 switch-table bytes, under the unchanged pinned compiler profile.

Trial's swimming idle state probes behind the actor at yaw +2048 +/-64 before
allowing backward movement. Either dry bank or a height below the actor clears
the down input. Dive/exit probes extend the border mask but retain the initial
50-unit escape vector instead of recalculating the main game's 100-unit vector.
Transitions apply the ten-point falling deduction to kind 0x11 as well as difficulty
one, retaining the earlier impact/death gates. The floor-align call is still made
but has no effect in trial. Item actions omit main cases 5/7/10..14, retaining
the aim/cancel/grapple, rice, caltrop and medicine-call paths. The retained medicine
entries do nothing. Death omits campaign blood emissions/pools, preserves the
kind-dependent initial RNG call on every map, and drops carried trial items on
both ordinary and stealth death completion.

tools/check_trial_actor_states.py passes 3,107 owned cases against retail,
rebuilt and independently linked C. It checks the added rear probes, retained
escape vector, signed falling thresholds/health, actual weapon timing lookup,
grapple/camera/item transitions, disabled medicine/floor/mine behavior, body
collision narrowing, stealth events, carried corpses and death drop calls.
Owned actor/model/clip/position/collision state, ordered calls, RNG, surrounding
guards and returning ABI agree. The boundary harness now intercepts independently
relocated callees within the same C unit as well as retail entry points; the
death drop check exposed the previously missing internal-call interception.

Five sequences carry 320 actual actor-dispatch ticks with supplied motion timing
and poses. Two death sequences also run the actual trial drop constructor, pool,
collision registration, item dispatcher and pickup motion across 128 item ticks.
Eight items are allocated once, leave the carrier table and reach landed-pickup
handlers; 472 supplied drawing calls agree. Terrain, pose acquisition/coordinate
publication, motion selection/timing, equipment, attack/jump requests and final
presentation remain boundaries. These are CPU/source integration checks, not
ordinary play or physical navigation/rendering evidence.

Main regressions pass 4,686 swimming, 1,661 transition/floor, 2,564 item and
1,332 death cases, plus 28 existing stealth sequences / 3,359 frames / 196 cues
and 84 skip/marker checks. The prior trial controls retain all 7,793 cases and
195 dispatch ticks with the corrected boundary harness. Required check-all
passes all thirteen images; test passes 34 tool tests and 260-file Python
lint/format. Assets and generated outputs remain ignored.

Exact C is now 940 image-local functions / 488,564 text bytes / 704 units.
Trial has 348 matching functions / 158,208 bytes / 247 units and 1,342 read-only
bytes among 379 reviewed entries; thirty complete drafts and one assembly
function remain separately counted. Main remains 480 matching C plus 34 complete
drafts. Data-only, handwritten and ordinary-play totals are unchanged.

Ten of the twelve trial actor-state handlers now have matching source. Next are
the attack (80029804) and hurt (8002ad28) handlers and their attack-start path,
alongside the documented main physics/attack/compiler-layout gaps. Continue the
full trial/other-image boundary census, remaining source data and SDK/indirect-call
audits, executable/module recovery and ordinary-play integration. The multi-image
goal remains active.

## Complete trial combat-controller drafts (2026-11-25)

Starting from `dbfd0ce`, StartCurrentActorAttack at 800230c8 / 1,476 bytes,
ControlCurrentActorAttack at 80029804 / 5,412 bytes and ControlCurrentActorHurt
at 8002ad28 / 2,408 bytes now have complete readable drafts. All twelve entries
in the trial actor-state table now have reviewed source, with ten exact and
attack/hurt still nonmatching. The three new entries add 9,296 retail text bytes
to source review, not to matching coverage. The partial trial census is now
382 entries: 348 matching C, 33 complete drafts and one handwritten function.

The corresponding main and trial drafts share src/shared/actor_attack_start.inc,
actor_attack.inc and actor_hurt.inc through explicit TRIAL_ACTOR_CONTROLS wrappers.
Main's compiled results are unchanged. Trial's starter rejects target kinds E0/F0
at its own entry gate despite their eligibility in the separate trial stealth
helper. It omits main's kind-two/map-twelve style remapping and restrictions,
retaining normal style selection, detection decrement, event-prefix skip, target
pose/health handoff and score arithmetic. Its 21-pointer module event table and
seven action pairs have verified bindings; this does not add data ownership.

Trial attack omits map/kind/random fire-arrow selection, always using the ordinary
arrow call at those release frames. Hurt drops matching carrier slots after the
first-frame knockback velocity call and before subsequent landing logic. Its
periodic airborne blood path still runs on map twelve. Other recoil, wait, sleep,
water, death handoff, combo, steering, clash and trail quirks remain shared.

The matching boundaries are explicit: hurt has the exact 2,408-byte size and
152-byte table, but independent shifts at 8002b42c/8002b430 are reversed. Attack
entry has the exact 1,476-byte size with eight A0/V1 allocation differences around
the stealth table lookup. Attack compiles to 5,404 versus 5,412 bytes and retains
main's 96-byte versus 88-byte frame, hoisted collision-disable constant/spilled
entry weapon pointer and folded initial range check. No compiler-only padding,
forced registers, instruction replacement or exceptional profile is used. All
three remain in nonmatching; the image build continues using their raw spans.

tools/check_trial_actor_combat.py independently links all 247 exact trial C units,
the existing assembly unit and the three complete combat drafts. Its 5,308 owned
cases cover normal/stealth entry, all 256 target kinds, three character event rows,
style thresholds, signed recoil/wait/loop arithmetic, knockback drops and blood,
combo priority, steering, projectile/grip frames, actual collision iteration,
wrapped clash midpoints, trail masks and the unchecked fifth trail slot. Additional
entry/callback cases preserve byte-wrapped attack-table indices, signed-short
status replies, the weapon pointer cached before presentation callbacks and
trail-stop exceptions. Paired-stealth playback executes through actual return;
real root commitment is checked against the supplied posed point after an abort.
Full owned buffers, ordered supplied calls, RNG, guards and returning ABI agree.
Local VECTOR boundary arguments compare the consumed values across the original
and draft's different stack frames, including the arrow's consumed pad field.

A carried sequence executes 64 actual actor-state and 64 item-dispatch ticks:
knockback drops four items once, proceeds through landing/downed/death, and the
items reach their landed handlers. Full pool/list/cursor and collision state,
carrier clearing and 256 supplied draws agree. Motion selection/advancement,
terrain and poses, equipment, effects/projectiles and final presentation remain
supplied. This is CPU integration evidence, not ordinary-play or physical
navigation/rendering proof. The existing trial AI combat checker is unchanged.

Main regressions pass 3,215 hurt, 1,309 attack and eighteen distance cases, plus
3,072 ordinary attack-entry and 655 complete paired-stealth-start cases. Their
existing documented supplied/internal sequence boundaries remain in place.
Required check-all passes all thirteen images; test passes 34 tool tests and
261-file Python lint/format. Exact C remains
940 image-local functions / 488,564 text bytes / 704 units, including main
480 / 273,884 / 360 and trial 348 / 158,208 / 247. Main's 34 complete drafts,
data-only and handwritten totals, and ordinary-play coverage are unchanged.

Continue main physics/attack and other compiler-layout gaps, with the trial
combat bodies exposing the same compiler boundaries for comparison. Complete the
remaining trial/other-image census, remaining executable/module and data/SDK/
indirect-call recovery, and ordinary-play integration. The full goal remains active.

## Exact trial damage, ledge entry and disabled resurrection (2026-11-25)

Starting from `7bd80c4`, ControlCurrentActorDamage at 800206e4 / 6,496 bytes,
ControlCurrentActorLedge at 800221b8 / 1,648 and ResurrectActor at 80040648 / eight
now match exactly, together with the 120-byte hit dispatch table at 80012248.
The damage controller shares src/shared/actor_damage.inc with main; main's
6,956-byte body and 120-byte table remain exact. Trial ledge entry is a separate
readable scalar implementation. No compiler-profile exceptions, dummy storage,
forced registers or instruction replacements are used.

Trial damage preserves the unused short delta subdivision after removing the
terrain-ray call. Kind 0x11 ignores player melee hits and receives triple melee
damage from other attackers, after the normal skill/armor/NPC scaling. Campaign
map-19 inventory manipulation, life-drain attacks and early-map damage reduction
are absent. The player death music lacks the streaming guard, and map twelve
still emits blood. Armor, guard thresholds, poison/sleep/confusion, defeat order,
signed health/recoil and root-yaw arithmetic remain intact. Both revival branches
consume inventory; dry-land resurrection returns null without reviving, while
the water path still sets maximum health after the existing empty healing entry.

Trial ledge entry snaps to cardinal directions and requires all three fan probes;
there is no diagonal retry or two-of-three rectangle exception. It accepts material
category 0x400 as well as zero, retaining the separate transition-table and centre
orientation checks. An existing hang builds a real sixteen-byte TerrainProbe,
executes GetTerrainEffect before testing eligibility, and returns two for a
nonnegative short result or one otherwise. Successful new grabs additionally
require a present farther sample no lower than the first edge. Campaign's map-23
unlock is absent. Main's separate ledge frame mismatch remains unresolved.

tools/check_trial_damage_ledge.py passes 5,348 cases with retail, rebuilt and all
250 independently linked trial C units plus the existing assembly unit and hurt
draft: 608 damage gates/kinds, 588 object hits/item timing, 868 melee scaling/guards,
474 revival/death/status, 2,468 ledge fans/search, 324 existing hangs and eighteen
carried actual trap checks. Full owned actor/model/clip/position/collision/auxiliary
buffers, globals, ordered supplied calls, RNG, surrounding guards and returning
ABI agree. The terrain transition matrix and orientation bits are tested separately;
query nodes have distinct addresses so centre capture persists across later probes.

A lethal hit carries through 64 actual actor-state and 64 item-dispatch ticks,
four real pool allocations/drops and 256 supplied drawing calls. Knockback proceeds
through landing and death, carrier slots stay cleared and the pickups reach their
landed handlers. The ledge sequences execute real trap activation: a failing reach
check still fires an arrow once, while later checks retain its activated state.
Terrain samples, poses, motion selection/timing, equipment, projectile/effect
construction and presentation remain supplied boundaries. These are CPU integration
checks; ordinary-play/navigation/rendering coverage is unchanged.

Main damage regressions pass 408 owned damage and 2,048 stealth-eligibility cases.
Required check-all passes all thirteen images; test passes all 34 tool tests and
262-file Python lint/format. Probe outputs, executable images and assets remain
ignored. Exact C is now 943 image-local functions / 496,716 text bytes / 707 units.
Trial is 351 / 166,360 / 250 with 1,462 read-only bytes. Its partial census contains
385 entries: 351 exact C, 33 complete drafts and one handwritten function. Main
remains 480 exact C plus 34 complete drafts; data-only and handwritten totals are
unchanged.

Continue the main physics/attack and other documented matching gaps. The initial
trial listing at 8001d4dc..8001ef98 was 6,844 bytes but contains two functions:
physics at 8001d4dc..8001e674 (4,504) and activation at 8001e674..8001ef98 (2,340),
as established in the next increment. The former merged-boundary assumption did
not contribute to coverage. Finish
the trial/other-image census, remaining executable/module and data/SDK/indirect-call
recovery, then ordinary-play integration. The complete multi-image goal remains active.

## Trial physics and exact actor activation (2026-11-25)

Starting from `90b6ca0`, trial UpdateCurrentActorPhysics has a complete readable
4,504-byte draft and UpdateActorActivation matches all 2,340 bytes. Both share
main-image source through src/shared/actor_physics.inc and actor_activation.inc.
Main activation remains exact at 2,092 bytes. Main physics remains a 4,416-byte
draft with 44 differing words; trial physics has the same 44-word pattern.
Thirty-two differences are stack references (80-byte compiled versus 104-byte
retail frame), with twelve remaining scheduling/register differences. No unused
storage, fixed-register variables or compiler-only scaffolding was introduced.

The earlier 6,844-byte trial listing merged two functions. Physics returns at
8001e66c/8001e670; activation begins its own 368-byte frame at 8001e674 and ends
before SetActorCollision at 8001ef98. The partial reference census now separates
these boundaries. This corrects an investigation note, not previously counted
exact coverage.

Trial physics removes the campaign fatal-fall special, drops held trial items
after hazard death, omits the death-music streaming guard and uses 16-unit missing
floor recovery and 64-unit stationary wall nudges. A short terrain effect of 19
suppresses blocked-wall sliding even when health/height prevents death. Player
actions 0, 0x100 and 0x200..0x204 add a low probe with Y minus 490 and a narrowed
width plus thirty. Water depths, signed widths, ordered weapon/body/prop contacts,
knockback RNG and the retained result controlling later prop pushes are preserved.

Trial activation selects a corpse-priority quota when more than half of active
actors are dead, unless the camera actor is attacking. Fewer than five active
actors select four heading-based resume slots. Retirement exempts kind family
0x10 and uses distance greater than 6,000. At fewer than twelve total actors,
all suspended actors in the view band may resume; otherwise its retained active
count limits them to ActiveActorLimit plus one. Retiring actors does not decrement
that captured count. The original partition swaps, home copies, visibility and
signed-health rules remain intact.

tools/check_trial_physics.py passes 1,161 cases: 282 recovery/low-probe,
416 water/effect/falling and 463 ordered-contact cases. Three carried sequences
execute 96 real-terrain falling/submerged ticks and 65 physics calls through a
lethal hit, 64 actor-state ticks and 64 item ticks. Four actual drops reach their
landed handlers, with 256 supplied draws. The authored eight-frame clip duration
agrees with the supplied motion timeline; physics and hurt compute the launch,
arc and landing themselves. Terrain height/probe, collision iteration, RNG,
direction/velocity, damage, hurt/death and item allocation/dispatch execute.
Contact generation, poses, motion selection/timing, equipment and presentation
remain supplied. These are CPU integration checks, not ordinary-play evidence.

tools/check_trial_activation.py passes 1,512 cases: 108 budget/cadence, 1,088 trial
policy, 286 ranges/headings, 21 home/live-callback and nine actual body-collision
lifecycle steps. All 256 kinds, 36-entry partitions, corpse policy, population
thresholds and stale counts are covered. Exact gate tests supply distance/heading
returns; the other groups execute retail math, including its approximate square
root (a 6,001-unit axis displacement yields 5,992). Real body collision allocation,
removal and reactivation preserve owner pointers, dimensions and corpse height.
Action, weapon and pose boundaries remain supplied.

Both checkers compare retail, rebuilt and all 251 independently linked trial C
units plus the handwritten compactor; physics also links its draft and hurt.
They compare full guarded owned memory, globals, ordered boundary calls and
returning ABI. Main regressions retain 331 physics and 457 activation cases plus
nine actual collision-body steps. Required check-all passes all thirteen images;
test passes 34 tool tests and 264-file Python lint/format.

Exact C is now 944 image-local functions / 499,056 text bytes / 708 units. Trial
is 352 / 168,700 / 251 with 1,462 read-only bytes. Its partial census has 387
entries: 352 exact C, 34 complete drafts and one handwritten function. Main
remains 480 exact C plus 34 drafts. Data-only, handwritten and ordinary-play
coverage are unchanged; probes, images and generated listings remain ignored.

Continue main physics/attack and the other documented matching gaps using both
image variants as evidence, then the remaining trial/other-image census and
game/engine bodies. Finish remaining executable/module, data, SDK and indirect-call
recovery and ordinary-play integration. The complete multi-image goal stays active.

## Exact main and trial hurt playback (2026-11-25)

Starting from `fa468ff`, ControlCurrentActorHurt now matches both complete bodies:
GAME.EXE at 8002ba28..8002c394 / 2,412 bytes and TRIAL.EXE at
8002ad28..8002b690 / 2,408 bytes. Each also owns its exact 152-byte switch table,
at 8001276c and 80012690 respectively. Both wrappers moved from nonmatching to
src and share src/shared/actor_hurt.inc under the ordinary pinned compiler profile.

The remaining main shifts at 8002c130/8002c134 and trial shifts at
8002b42c/8002b430 resolve by expressing the downed delay as one conditional value
and comparing the decremented loop against that delay. The sleep flag still
selects -60; other ordinary kinds use negated truncating division of health loss
by two. Nonhuman kinds retain zero. Short loop wrap, negative-frame return,
strict comparison and callback order are unchanged. No padding, register pins,
inline assembly or compiler-option exceptions were added. Earlier operand-only
rewrites changed other branches; the retained combined scalar form matches all
instructions in both images.

The main checker now explicitly compares three machines: original, rebuilt and
independently linked exact C/table, including every machine in its full-state
comparison. All 3,215 owned cases and 50,800 existing JP records across 127 kinds
pass. Those records execute actual motion selection/recovery, arithmetic, RNG
and movement. Poses, spline publication, root commitment, presentation, equipment,
floor alignment, alerts and death retain their documented supplied boundaries.

Trial combat passes 5,308 cases; damage/ledge passes 5,348; physics passes 1,161.
Their independently linked matching source set now supplies hurt directly,
removing its separate draft overrides. Each retained lethal/hurt handoff runs
64 actor and 64 item ticks, four real drops through landing and 256 supplied
draws; physics additionally executes 161 physics calls with actual terrain queries.
These remain CPU/source checks with their documented contact-generation, pose,
motion-timing, equipment and presentation boundaries. Ordinary-play coverage is
unchanged.

Required check-all passes all thirteen images. Test passes 34 tool tests and
264-file Python lint/format. Exact C is 946 image-local functions / 503,876 text
bytes / 710 units. Main is 481 / 276,296 / 361 with 2,198 read-only bytes and 33
remaining drafts. Trial is 353 / 171,108 / 252 with 1,614 read-only bytes and 33
drafts. Main's 520 reviewed game-region boundaries and trial's partial 387-entry
census are unchanged. Data-only and handwritten totals remain separate.

Continue attack entry/playback, physics and the other documented main matching
gaps, plus remaining game/engine recovery and the all-image boundary/data/SDK
audit. The complete multi-image goal remains active.
Additional attack-entry lookup probes (column-base, table-pointer and assignment
inside the effect test) retain its eight A0/V1 differences. Conditional event
selection and split row pointers change the size and are not adopted. Their
evidence remains ignored in .build/main-controller-layout-20261125.

## Shared trial projection, face packets and spline assembly (2026-11-25)

Starting from `2f9a908`, five more trial game/engine bodies use the reviewed main
handwritten sources. ProjectModelVertices at 80018c3c is 560 bytes; its software
variant at 80018e6c is 636; its clamped variant at 800190e8 is 824. DrawModelFaces
at 80019420 owns 5,832 bytes through the motion-loader boundary at 8001aae8,
including its 56-byte dispatch table. EvaluateSpline at 8002ec4c is 204 bytes.
All five complete spans match after linking against trial globals and addresses.
No instructions, assets or generated listings were copied into new source files.

Trial DrawModelInstance's direct calls verify all four rendering entries.
GetSpline calls EvaluateSpline at 8001bc28. DrawModelFaces and the SDK work-pointer
accessors independently establish SdkWorkBase at 800ca848. SDK initialization at
80066018/8006601c sets ZSF3 to 0x155, as in the existing face oracle. These are
verified T2 identities and bindings, not inferred T1 debug symbols.

tools/check_model_pipeline.py runs both game.exe and trial.exe against retail,
rebuilt and independently relocated versions of the five assembly units. The
source path poisons all five original spans, including the original face table.
Each image passes 792 cases: 133 software projection, 94 batch/clamped, 315 full
packet/ordering/subdivision, 98 carried projection/face pairs and 152 spline
arithmetic cases, plus the retained software depth-subtraction overflow trap.
Returning stack, GP and saved registers are checked. Guarded inputs, projected
vertices, complete packet arenas, ordering links and work cursors are checked.

The carried cases use both RAM and scratchpad, triangle and quad faces, all seven
valid draw modes and seven depths across clipping/subdivision/fog boundaries.
They retain the packet cursor and ordering chains for seven successive draws.
Software count+1, rounded batch triples and final lookahead remain observable.
H and RTPT results are supplied; NCLIP, AVSZ3 and spline MVMVA use the existing
bounded operation models. Matrix setup/draw dispatch, full GTE behavior, GPU
timing/rasterization and ordinary play remain outside this new fixture. Positive
face counts with invalid modes 7..15 still have the original unchecked dispatch;
only their nonpositive-count exits are covered here.

TrialMachine now hooks spline COP2 operations at the independently relocated
evaluator as well as its retail address. Its existing engine checker retains
1,905 owned cases, and the trial model checker retains 357. The main motion
regression retains 152 evaluator, 110 tangent/seek and 176 playback cases.
Trial graphics retains 1,631 cases, including presentation and compaction.
Required check-all passes all thirteen images; test passes 34 tool tests and
265-file Python lint/format. Verification logs remain ignored in
.build/trial-handwritten-20261125.

Exact C remains 946 image-local functions / 503,876 text bytes / 710 units.
Trial remains 353 C functions / 171,108 bytes / 252 units, plus 1,614 read-only
bytes and 33 complete drafts. Its handwritten count rises from one / 108 bytes
to six / 8,164 text-section bytes; main remains six / 8,164. The added 8,056 bytes
are assembly coverage, not C. Trial's partial reference census rises from 387 to
392: 353 exact C, 33 drafts and six handwritten functions. Initialized-data-only
ownership and ordinary-play coverage are unchanged.

Additional readable main attack probes (paired/per-collision inline disabled
tests, signed/unsigned flag forms and alternative initial range tests) do not
match. The compiler retains the disable mask in a saved register and spills the
weapon pointer, unlike retail; most forms remain 5,584 versus 5,592 bytes with
96-byte versus 88-byte frames. They remain ignored in
.build/main-attack-shape-20261125. Physics still has 44 differing words in each
image, including its unexplained 80-byte versus 104-byte frame. No dummy storage
or register pinning is introduced to close these gaps.

Continue main attack/physics and the other documented C gaps, then remaining
trial/other-image game/engine recovery, the full boundary/data/SDK audit and
ordinary-play integration. The complete multi-image goal remains active.

## Trial mission HUD and carried presentation state (2026-11-25)

Starting from `5ac147d`, the ten complete boundaries at 80044204..80045454 now
have readable source. Eight bodies / 3,236 bytes match in six C units: reset/draw
failure prompts, start/draw time notices, mission timer, full mission HUD, numeric
glyphs and health-slot registration. DrawHudNumber shares its unchanged 392-byte
implementation with GAME through src/shared/hud_number.inc. Trial health requests
always install a 300-tick lifetime; unlike main, kind-family 0xe0 is not indefinite.
Null/duplicate/full requests retain their original behavior, including no refresh.

The complete 956-byte initializer draft emits 952 bytes. The notice atlas height
division lacks retail's redundant halfword mask; the remaining code agrees after
accounting for the shifted copy-loop branch. Its three final timer stores now
follow retail order explicitly. The complete 496-byte clock draft emits 492 with
the original 72-byte frame. It reuses the sprite address where retail rematerializes
it, with corresponding saved-register/scheduling differences. Neither draft is
counted as exact C; no dummy locals, pinned registers or compiler-only padding
were introduced. Further scalar division and pointer-loop probes remain ignored.

Trial-specific recovery retains eleven resource loads from the trial/menu/tif.arc
bundle, full sprite-copy padding, atlas-height division, health-frame positions,
and initialized/retained quad fields. Timer drawing preserves cached elapsed ticks,
post-label reloads, the positive-limit countdown and upper-only untimed clamp.
The seven clock glyph slots preserve signed division/remainders, first-zero
suppression, wrapped atlas/positions, live height reads and cached UV restoration.
Notices retain their scale between zoom and fade phases. Failure prompts keep
their 180-tick lifetime, 32/64 thresholds, live widths and cached atlas rows.
The main draw keeps poison/breath arithmetic, pulse overflow, five independent
health timers and goal-2 enemy groups/remainders with the tick-selected sprite.

tools/check_trial_hud.py passes 19 initialization/reset, 323 clock/timer/prompt,
132 numeric, 352 ownership and 121 drawing cases, plus two division traps.
Retail, rebuilt and independently linked C/drafts check full guarded state,
ordered submissions and returning ABI. Twelve authored eleven-entry archives
execute real pointer relocation and sprite-template/SDK texture-page arithmetic.
A carried 493-call sequence runs 484 HUD/failure frames, exercises all ten HUD
bodies and retains state through 128-tick notices, five 300-tick health slots and
180-tick failure fades. File/TIM replies, item-strip drawing, final sprite/quad
submission and sound remain supplied. This adds no rendered-pixel or ordinary-play
evidence. The older mission-loop fixture still supplies its HUD boundaries.

Main HUD regression retains initialization, 480 numbers, 352 ownership, 67 drawing
cases and two traps, plus all 4,260 saved JP updates / 43,063 numeric draws / 322
health requests. Trial mission retains 330 helper, 94 full-loop / 26,356-frame and
154 boundary cases. Required check-all passes all thirteen exact images; test
passes 34 repository tests and 266-file Python lint/format. Logs and probes remain
ignored in .build/trial-hud-20261125.

Exact C rises to 954 image-local functions / 507,112 text bytes / 716 units.
Trial is 361 / 174,344 / 258, plus 1,614 read-only bytes and 35 complete drafts.
Its partial census has 402 entries: 361 C, 35 drafts and six handwritten bodies.
Main remains 481 / 276,296 / 361 with 33 complete drafts. Handwritten/data-only
ownership and ordinary-play coverage are unchanged.

Fresh main corpse probes (conditional turn, conditional steering and their
combination) retain 760 bytes and 22 register differences; a conditional steering
mask grows to 772. These are saved in .build/actor-corpse-flow-20261125 and do not
change the draft. Next: the documented main game/engine matching gaps, trial HUD
drafts and real item-strip handoff, remaining trial/other-image boundaries and
data/SDK ownership, followed by broader ordinary-play evidence. The goal is active.

## Main/trial model color-bank ownership and renderer handoff (2026-11-25)

Starting from `9dce2d0`, src/game.exe/model_color_data.c owns both 256-word mutable
model color banks. The complete 2,048-byte initializer matches at GAME 80081544
and TRIAL 80077270: the first word is 255 and every remaining byte is zero.
CreateModelInstance tests that full-word sentinel only while relocating a new
header, then initializes both banks through SetModelColors. The initializer is
not a grayscale palette. Sharing it leaves the distinct main/trial color effects
intact: main saturates blue at 247; trial wraps and replaces zero with 255.

tools/check_model_color_data.py runs retail, rebuilt and independently compiled
data/consumers for both images. The independent path relocates the banks to
801a8000, poisons their original location and rejects reads there. Existing
coverage adds 53 cases per image: thirteen color transitions, 24 carried effect
calls and sixteen model creation/release variants, including pre-relocated
headers, sentinel handling and forward hierarchy links.

Each image also carries seventeen load/color/release calls through 105 actual
DrawModelInstance/DrawModelFaces calls. Distinct authored RGB banks, repeated
nonzero modes, mode changes/restores and RGB replacement during an active effect
feed both triangle and quad faces across all seven draw modes and three depths.
Real model allocation, header relocation, coordinates/SDK rotation, color packing,
backup/restore, bank selection and independently linked handwritten face packets
execute. Complete banks, backups, pointer selection, packet arenas, ordering links,
cursor, guards and returning ABI agree. Camera matrices/projected vertices and
the existing bounded face COP2 operations are supplied. This is source/CPU data
evidence, not a rendered image, device timing or ordinary-play capture.

The general trial independent-source loader now loads pure initialized-data units
from C at their normal bindings. Mixed text/data units remain explicitly rejected
pending a declared fixture layout. The separate color-data fixture verifies
relocated consumers; loading data at its normal address is not counted as that
proof. The face packet scalar checker accepts an explicit palette so the carried
sequence checks the actual effect results without overwriting a global oracle.

Regressions retain 792 renderer/spline cases and one depth trap per image,
1,905 trial engine cases and 357 trial model cases. Required check-all passes
all thirteen images; test passes 34 repository tests and 267-file Python checks.
Ignored logs are in .build/model-color-data-20261125. The independent source
sequence supplies ordinary projection but executes final packet emission; the
old model draw fixture retains its separately documented submission boundary.

Initialized-data-only ownership rises to 39 units / 44,215 bytes: sixteen main
units / 18,262 bytes, twenty-two game data-module units / 23,905 bytes, and one
trial unit / 2,048 bytes. Main's C data section is now 17,535 bytes, alongside
unchanged small-data/read-only sections. Exact C remains 954 image-local functions
/ 507,112 text bytes / 716 units. Main's 33 and trial's 35 complete drafts, all
function inventories, handwritten coverage and ordinary-play coverage are unchanged.

Main RegisterMapObjectCollision probes using separate kind equality, a signed
interval, <= comparison and a kind local all retain the 560-byte candidate
against 564 retail bytes. Casting kind before subtraction grows to 568; a switch
shrinks to 556 with other changes. No source replaces the existing draft. The
probes are ignored in .build/main-object-range-20261125. Continue the documented
main game/engine matches and remaining code/data/SDK ownership, with full
ordinary-play integration still required. The complete multi-image goal is active.

## Trial item strip, carrier icons and full HUD handoff (2026-11-25)

Starting from `669b85f`, DrawItemHud at 80039940..80039c14 now matches all 724
bytes. The main image's already exact 444-byte body moves unchanged into
src/shared/item_hud.inc. The trial variant retains its four carrier slots after
pickup-notification drawing. Slot zero does not advance X: the next owned slot
can overlap it at -40. Later owned slots advance X by 24. Each slot reloads the
live player and signed item-kind entry; these are not cached or bounds-checked.
The selected/start high-bit gates suppress the complete strip, including carrier
icons and notification aging. The table's ordinary IDs remain 1, 7, 8 and 9.

tools/check_trial_item_hud.py adds 431 scalar strip/carrier cases on retail,
rebuilt and independently linked C. They cover selected and row boundaries,
empty/sparse/full inventory, all sixteen carrier masks, authored signed/duplicate
kind entries and callback changes to inventory, selection, player, notice queue
and later carrier slots. Guarded state, ordered calls and returning ABI agree.
Numeric drawing is supplied for these isolated cases.

A separate retained-state sequence executes 391 actual calls across 320 full-HUD
frames. Real initialization/relocation, item selection/search, pickup queue,
health ownership, timers, clock and numeric source execute, including the two
already documented HUD drafts. Five pickup requests overflow the four-slot
queue; later requests, selection and carrier changes continue across frames.
Five disabled-selection frames freeze notices. The tracked health slot expires
at frame 299, and the time notice expires normally. The sequence executes 2,155
numeric calls and supplies 15,192 final sprite submissions. File/TIM replies,
final sprite/quad submission and sound remain supplied; this is CPU/source
integration evidence, not ordinary play or rendered pixels.

Regressions retain 168 campaign notification and 365 strip cases, plus all 4,260
saved JP updates / 4,040 notice updates / 730 pickup requests. The existing trial
HUD suite retains 947 owned cases, two division traps and 493 carried calls /
484 frames with its separate bounded strip. Required check-all passes all
thirteen images; test passes 34 repository tests and 268-file Python lint/format.
Probes, images and logs remain ignored under .build/trial-item-hud-20261125.

Exact C rises to 955 image-local functions / 507,836 text bytes / 717 units.
Trial is 362 / 175,068 / 259, with 35 complete drafts and six handwritten bodies
among 403 partially inventoried boundaries. Main remains 481 / 276,296 / 361,
with 33 complete drafts. Initialized-data, assembly and ordinary-play coverage
are unchanged. Continue main game/engine matching gaps and data/SDK ownership,
remaining trial boundaries and the other images. The full goal remains active.

## Music, narration and ambience data with actual consumers (2026-11-25)

Starting from `a055b0e`, three readable data sources recover four image-local
units / 656 initialized bytes. MissionMusicTracks owns nineteen eight-byte cues
and their zero terminator at GAME 80081244 and TRIAL 80076df0 (160 bytes each).
IntroductionTracks owns 35 cues and a terminator at GAME 800812e4 (288 bytes),
including the nonconsecutive ID 117. AmbientSoundIntervals owns 24 signed map
intervals at GAME 80085c78 (48 bytes). The music table is shared unchanged by
both images. Its first three cues repeat; the remaining sixteen do not request
callback repetition. Packed-BCD start/end times and every channel are retained.

Mission and actor/death callers now use the same typed MissionMusicTracks name,
replacing byte-array aliases that referred to the identical address. The original
alias bindings remain available to older evidence/fixtures. This introduces no
algorithm change. Introduction lookup stops on a zero ID, whereas XA lookup
stops on a zero end time. Ambient zero disables sound, negative intervals use
random timing, and positive intervals use retained game ticks.

tools/check_audio_tables.py checks retail, rebuilt and independent C with tables
relocated and original reads rejected. Main passes 438 selections / 1,716 carried
calls / 672 actual XA updates; trial passes 72 / 444 / 240. Every cue and all gaps
through ID 118, negative IDs, a narrowed full-word ID and three authored archive
positions exercise lookup, channel filtering, BCD sector ranges, seek/read/start,
end handling, repetition and cleanup. Complete tables/guards, XA state and
returning ABI agree. CD/SPU replies and callback registration are supplied.
These are control-flow updates with authored drive status, not streamed audio.

The relocated ambient table and independently linked ambient/sound consumers
retain 880 edge cases and carry all 24 actual map settings through 320 ticks
each: 7,680 ticks / 109 supplied key-ons. Actual RNG, cooldown, pitch and voice
restoration execute. Seven full introduction sequences add 4,064 supplied frames
with relocated narration data and its real lookup. Introduction resources,
input, XA readiness/completion and final presentation remain supplied; actual
XA data consumption is checked by the separate catalog sequence. None of these
checks establish audible output or ordinary play.

Initialized-data-only ownership is now 43 units / 44,871 bytes: nineteen main
units / 18,758 bytes, twenty-two game data-module units / 23,905 bytes and two
trial units / 2,208 bytes. Main's C data section is 18,031 bytes; its existing
small-data/read-only sections are unchanged. Exact C remains 955 image-local
functions / 507,836 text bytes / 717 units. Draft, handwritten and ordinary-play
coverage are unchanged. Trial narration/theme tables, remaining initialized/BSS
ownership and the SDK/full-boundary audits remain open.

Main chase probes using VECTOR and a two-field position record both emit 428
bytes against 412 retail bytes. The model-color loader with two local CVECTORs
emits 348 against 308. These natural aggregate forms do not explain the frames;
the reviewed scalar drafts remain unchanged, with no padding or register pins.
Probes are ignored under .build/main-engine-structures-20261125; audio outputs
are ignored under .build/audio-tables-20261125. Continue the main game/engine
matching gaps and source ownership, the remaining images and ordinary-play
integration. The complete multi-image goal remains active.

Audio-data regressions retain 528 rumble, 120 voice-bank, 620 playback, 92 spatial
and 880 ambient cases, plus all 8,000 saved JP audio calls (2,672 direct,
2,653 positional and 2,675 ambient). Introduction retains all 49 saved traces /
36,516 drawing snapshots, 141 title/early-exit cases, 49 narration transitions
and five callback-mutation cases. Trial mission retains 330 helpers, 94 complete
cases / 26,356 frames and 154 boundary cases after the typed table-name change.
Required check-all passes all thirteen images; test passes 34 repository tests
and 269-file Python lint/format. These regressions retain their documented
supplied boundaries and add no ordinary-play coverage.

## Trial water transitions and disabled healing (2026-11-25)

Starting from `f4f9e84`, ControlCurrentActorWater at 800229e8..80022e9c now
matches all 1,204 bytes. The existing 1,100-byte campaign controller moves into
src/shared/actor_water.inc; the trial wrapper adds its 104-byte drowning rule.
After ordinary depth handling, kinds 0x10..0x1f with nonzero health emit a splash,
request action b08 at speed mode one, change action and then clear the live
actor's health. Negative health also enters this path. The actor/motion globals
remain live across callbacks. When motion selection succeeds, the final action
comparison returns zero and the outer dispatcher executes death in the same
frame. The common kind-75 exemption, zero-health clip-end selection, surface
snaps, wading recovery, height narrowing and animation restart remain intact.

SpawnActorHealing at 80033100..80033108 is the original empty trial entry.
Damage, swimming and item callers establish its identity; it neither reads its
arguments nor spawns particles. The campaign effect implementation is unchanged.
This is a reviewed retail no-op, not a placeholder for unrecovered code.

tools/check_trial_water.py adds 850 scalar cases, nine callback-mutation cases
and 24 disabled-entry cases against retail, rebuilt and independently linked C.
The checks cover all water action groups, signed health, kind boundaries,
requested/live motion disagreement, failed supplied motion changes, short/word
wrapping and live actor/position/motion changes at external calls. Complete owned
regions, guards, ordered calls, requests, returns and returning ABI agree.
Recovery, action selection and presentation are supplied in these isolated cases.

A retained 64-tick swimming sequence executes actual water, swimming, recovery
and action wrappers. It consumes one breath item, calls both actual disabled
breath/healing entries, crosses depth transitions and returns to standing via
two real recoveries. Four retained drowning sequences add 192 actor and 192
item-dispatch ticks: three kind-group cases (including negative health) enter
death in the first frame, and a player reaches drowning through periodic breath/
health drain. Actual death, collision cleanup, pool allocation and pickup
handlers drop sixteen carriers through landing, with 620 supplied draws.
Terrain, poses, motion selection/timing, equipment and presentation remain
supplied; these CPU/source checks do not add ordinary-play evidence.

Campaign regression retains 55 priority/action, 1,732 breathing, 488 camera/item,
720 falling and 139 water cases, plus all 24,000 saved JP dispatch records.
The trial state regression retains 3,107 cases, 320 carried actor ticks, 128
item ticks, eight drops and 472 supplied draws. The two new bodies add 1,212
exact text bytes: global exact C is 957 image-local functions / 509,048 text
bytes / 719 units. Trial is 364 / 176,280 / 261, with 35 complete drafts and six
handwritten bodies among 405 boundaries in its partial census. Main remains
481 / 276,296 / 361 with 33 complete drafts. Data and handwritten coverage are
unchanged. Generated probes, linked code, images and logs remain ignored under
.build/trial-water-control-20261125 and .build/fixtures.

Required ./dev.sh ./Build check-all passes all thirteen images; ./dev.sh ./Build
test passes 34 repository tests and Python lint/format across 270 files.

Continue the main game/engine matching gaps, data/SDK and indirect-call audits,
remaining trial boundaries and all other images, followed by ordinary-play
integration through the existing BizHawk workflow. The full goal remains active.

## Effect dispatch and particle-burst source data (2026-11-25)

Starting from `1906eec`, two shared data sources recover the complete 540-byte
effect block in each main/trial image. EffectDrawFunctions has fifteen named
function pointers at GAME 80083734 and TRIAL 80079328. The following 480 bytes
hold separate point and rectangle weights/shifts: twelve four-word weight rows
and twelve shift words for each kind. The point and rectangle initializers are
identical, but retain distinct storage and symbols. Row eight remains
{2, 4, 6, 4}; no symmetry adjustment is made. Main's following MapSettings and
trial's following IdentityMatrix establish the end boundaries independently.

All thirty image-local table pointers resolve to existing reviewed bodies;
seven previously implicit main bindings are now explicit for standalone linking.
No new function entry or SDK identity is guessed. The build verifies every
initializer byte and all thirteen images remain exact. Header size 15 documents
the established table extent without adding index checks.

tools/check_effect_data.py independently compiles the data and its dispatcher/
burst consumers, moves the entire block and rejects reads at both aliases of
its original address. Each image passes 192 weighted cases, 120 directed cases
and twenty routing cases against retail/rebuilt/source. Authored coefficients,
shift counts, signed/narrowed arithmetic, overlapping inputs and untouched pads
retain the existing scalar oracle. Routing checks all fifteen bounded handlers,
forward/reverse lists and callbacks changing a later handler, a later table
entry or the next link. Full owned state, guards, ordered calls and returning
ABI agree. The routing callbacks are supplied; that check alone does not execute
all fifteen effect implementations.

A separate retained 32-frame sequence per image executes actual pool allocation,
point/rectangle constructors, weighted/directed initialization, scratchpad
dispatch, motion, transforms and removal. Two waves of mixed particles make four
constructions, 36 actual handler updates and 272 supplied tile submissions per
image. Both waves retire naturally, freed slots are reused and the pool cursor
returns to its base. Projection, matrix composition, final tiles and the campaign
map-effect callback remain supplied. This does not establish rendered pixels,
ordinary play or the remaining full-scene integration.

Main effect regressions retain 64 construction/reset, 240 selection/clear,
nine removal-list, 378 ambient and 336 mutable-list/stack cases. Trial retains
2,786 effect cases/operations, including 810 carried texture ticks and 46 traps,
and 2,725 particle/trail/packet cases/operations. The latter includes 112 carried
trail frames and 462 actual packet submissions, with its documented projection/
device boundaries supplied. Required check-all passes all thirteen images;
test passes 34 repository tests and 271-file Python lint/format.

Four additional data units / 1,080 bytes raise initialized-data ownership to
47 units / 45,951 bytes: 21 main units / 19,298 bytes, 22 game data-module units /
23,905 bytes and four trial units / 2,748 bytes. Main C data is 18,571 bytes;
its read-only/small-data ownership is unchanged. Exact C text remains 957
image-local bodies / 509,048 bytes / 719 units, including main's 481 exact bodies
and 33 complete drafts. Handwritten, inventory and ordinary-play coverage are
unchanged.

Fresh main RegisterMapObjectCollision signed-range, widened-constant and natural
inline-predicate probes still emit 560 bytes against 564; switches emit 556. They
do not explain the missing halfword mask and do not replace the scalar draft.
Probes remain ignored in .build/main-engine-matching-20261125; effect outputs are
in .build/effect-data-20261125 and .build/fixtures. Continue the main game/engine
matching gaps and remaining source data, then every other executable/module and
the full boundary/SDK/indirect-call and ordinary-play audits. The goal is active.

## Trial system block and shared executable handoff (2026-11-25)

Starting from `e36b895`, the complete 1,652-byte system block at
80014e74..800154e8 is reviewed. LaunchExecutable (288 bytes) and SystemOut
(36 bytes) compile exactly from the existing GAME sources. Main/trial comparisons
have thirteen and two changed words respectively, all verified calls/address
relocations. The launcher is reached by both mission exit paths; the fatal
wrapper is reached by allocation, file, sound-bank and collision failures.

Launch preserves signed-short cleanup counts, rechecks the count after each
callback and reads each handler live. CD mode and executable reads retry without
limits; VSync callbacks are disabled before cleanup and restored before reading.
Only EXEC's stack address/size are changed, to 801ffff0 and zero. SystemOut
selects the default title only for a null argument, runs the diagnostic menu
without entries, then calls exit(0) without returning. No source body is duplicated.

The adjoining InitSaveState (80014f94 / 316) differs from GAME only at its two
memset calls. It retains the same complete 312-byte draft, including stock,
record, slot and option defaults over all 0x828 saved bytes. No direct caller was
found in the scanned trial game region; its identity follows the complete body
and fixed saved-state accesses. DebugMenu (800150f4 / 1,012) has 42 relocated
words and no other body differences from GAME. Its shared draft remains 1,064
bytes. Both are now recorded as reviewed trial drafts, outside exact C coverage;
the original compiler residuals remain unresolved.

check_system.py now runs three independent lanes for both images. Ten launch
cases cover negative/maximum cleanup counts, growth/shrinkage, replacement of a
later callback, modified mode bytes across CD retries and executable read retries.
A retained sequence executes three real registrations (including a duplicate),
then two launches with six callbacks. The first callback tail-calls actual
registration to append a new callback during traversal; the second launch repeats
that registration. New entries reseed the actual RNG, while duplicates preserve
it. Callback bodies and transport remain supplied.

Four complete-buffer save cases execute actual memset and preserve guards, clear
order and ABI. Six fatal cases execute SystemOut and the complete menu, reaching
exit(0) after confirm/cancel, held-input release and idle/directional frames with
null or explicit titles. Ordered text/presentation/input events, all owned state,
callee-saved registers and the pending 24-byte fatal frame agree. The terminal
exit is observed and stopped; no BIOS exit or executable transfer is claimed.

check_debug_menu.py now accepts explicit target symbols and GP. Both images retain
278 transition/cache/alias cases and twenty consecutive menu sessions with actual
SDK strncmp/strncpy. Empty menus, negative cached selections, wrapped replacement
indices, paging, input repeats, overlapping titles and live callback changes remain
covered. Font output, pad sampling, presentation and VSync are supplied, so these
checks establish CPU/source behavior rather than rendered UI or ordinary play.

Two exact entries / 324 text bytes raise global C coverage to 959 image-local
functions / 509,372 text bytes / 721 units. Trial becomes 366 / 176,604 / 263 with
37 complete drafts and six handwritten functions among 409 reviewed entries in
its partial census. Main stays at 481 exact functions / 33 drafts. Initialized
data, assembly and ordinary-play coverage are unchanged. Generated comparisons,
linked fixtures and logs remain ignored in .build/trial-system-20261125,
.build/match and .build/fixtures.

Continue main game/engine matching using primary instruction/type evidence, the
remaining trial/other-image boundaries, SDK/data/indirect-call audits and the
existing BizHawk ordinary-play workflow. The full multi-image goal remains active.

Required ./dev.sh ./Build check-all passes all thirteen exact images, and
./dev.sh ./Build test passes 34 repository tests with 271-file Python lint/format.
Main file regressions retain 333 hashes, pack/path cases, eight read-setup and
thirteen polling cases, bundles and cleanup/RNG checks. Trial I/O retains all
1,310 cases. Trial mission retains 330 helpers, 94 complete cases / 26,356 frames
and 154 boundary/live-handoff cases, with the existing supplied boundaries.

## Trial mission reset and objective placement handoff (2026-11-25)

Starting from 470a685, two new engine/data boundaries at 80051e40..80052300 are
reviewed. ResetTrialMissionData matches its complete 164-byte body. The adjoining
ResetTrialMissionPlacements has a complete 992-byte draft against 1,052 retail
bytes and a relocated 28-byte switch table; it remains outside exact C coverage.
Its 152-byte frame versus the draft's 56 and register/constant scheduling still
need explanation. No unused array, frame padding or generated byte patch is added.

The exact reset owns the 8 KiB mission clear, three descending -1 record markers,
1,024 empty packed objects, the +274 short default and the placement reset call.
The retained mission type now covers this verified extent while preserving the
known packed-map and placement offsets and leaving unknown fields explicit.
Meanings of the three records, +274 and other retained regions remain open;
this is not completion of the saved-file format or initialized-data ownership.

The placement draft preserves the low-short reset argument, 1,024 cell-tag writes,
twenty real SDK route clears and their pre/post field writes, default player
placement and all seven objective choices from the per-map actor-kind lists.
The settings controller's full-reset calls and mapmake's zero-argument refresh
call distinguish the two modes. Objective 2 uniquely retains its actor kind in
refresh mode. Unrecognized objective nibbles reserve only the player, and the
routine does not populate working-cell placement tags itself.

The new check_trial_mission_data.py passes 320 scalar, 168 aliased-list and 96
live-clearing cases in retail/rebuilt/independently linked C. It compares complete
mission/grid state, guards, actual clear inputs and returning ABI, including
signed map indices, short narrowing and callback changes to current/earlier
records. Forty-two retained sequences then execute full reset, objective setup,
real map decoding and actor construction/setup handoff for seven objectives,
three authored themes and motion success/fallback. The decoder expands 43,008
cells per lane; real AI assignment and trial inventory entry points execute.
Model construction, motion/equipment, pickups and pad replies remain supplied.
No ordinary-play or rendered-scene coverage is added.

Global exact C is now 960 image-local functions / 509,536 text bytes / 722 units.
Trial is 367 / 176,768 / 264, with 38 complete drafts and six handwritten bodies
among 411 reviewed entries in its partial census. Main stays at 481 exact bodies
and 33 drafts. Initialized data, handwritten assembly and ordinary-play counts
are unchanged. Trial's remaining tail candidates are still unreviewed boundaries;
automatic disassembly is not a completed census or source recovery.

Required check-all passes all thirteen images; test passes 34 repository tests
and 272-file Python lint/format. Regression passes 789 patrol, 1,024 placement
and 36 live-boundary cases, four actual patrol lifetimes / 320 AI ticks, and
fourteen complete mission returns / 3,167 frames. Actor-editor checks retain
3,600 cases and 64 carried calls / 228 events. Map-resource checks retain 218
cases/operations with their existing supplied acquisition/device boundaries.

Detailed caller/type/provenance evidence is in SOURCES.md. All generated probes,
comparisons, disassembly and logs remain ignored in .build/trial-mission-data-20261125,
.build/trial-engine-tail-20261125, .build/match and .build/fixtures. No sibling
repository is modified. Continue the main game/engine matching gaps and data/type
evidence, remaining executable/module boundaries, SDK/indirect-call audits and
the existing BizHawk ordinary-play workflow. The full goal remains active.

## Shared SDK trigonometry and movement consumers (2026-11-25)

Starting from 3f362db, the complete rsin (60 bytes), sin_1 (144) and rcos (160)
bodies now match in GAME.EXE and TRIAL.EXE. Their quarter-sine table owns 1,025
signed shorts / 2,050 initialized bytes per image, excluding following padding.
Full normalized comparisons with the exact T1 rebuild verify every instruction;
only helper calls, internal absolute jumps and quarter-table relocations differ.
T1's original GEO_00/GEO_01 labels support the text-group attribution, not a claim
of recovered T2 debug symbols. SOURCES.md records all addresses and provenance.

Readable scalar C preserves sign-before-mask reduction, inclusive quadrant
endpoints, signed halfword loads and INT_MIN negation wrap. Complete text groups
use pinned GCC 2.7.2; ordinary game code remains on GCC 2.8.1. Natural common-return
C is exact with 2.7.2 while 2.8.1 differs. The compiler choice is tied to fixed
source paths and the complete recorded function list/extent, with regression
tests rejecting partial or assembly ownership. No instruction patches, forced
registers, frame padding or per-function flag overrides are introduced.

check_sdk_trig.py compiles each original group separately and links it with the
actual GetMoveSpeed/GetMoveVector C consumers under their usual 2.8.1 profile.
All five bodies execute in an independent arena with the C quarter table moved;
the original table is poisoned and reads from it are rejected. Retail, rebuilt
and independently linked source agree on 53,265 scalar and 2,520 movement/alias
cases per table per image. Both the retail values and an authored signed table
with nonzero endpoints and signed extrema run, totaling 213,060 scalar and 10,080
movement/alias cases. All phases, six full-width signed angle ranges, helper
guard reads, fixed-point overflow/narrowing and overlapping outputs are covered.
Returns, exact table indices, guards, non-stack writes and returning ABI agree.
Math and movement callees execute without supplied substitutes. The checker
avoids a Unicorn write-hook fault on delay-slot stack stores; returning stack
and saved registers are checked separately. These are CPU/source arithmetic
checks, not ordinary-play, terrain or rendered-scene evidence.

Exact C becomes 966 image-local functions / 510,264 text bytes / 726 units.
Main is 484 / 276,660 / 363, including 481 game functions plus three SDK bodies.
Its 33 drafts and six handwritten functions still complete the same 520-entry
reviewed game-region census. Trial is 370 / 177,132 / 266, including 367 game/
engine functions plus three SDK bodies; 38 drafts and six handwritten functions
bring its partial reviewed census to 414. The main SDK inventory remains
449 provisional entries, now with three reviewed. Its helper's former 148-byte
automatic extent includes four verified zero alignment bytes after the actual
144-byte function; the report retains this discrepancy and gap. The existing
game-region extent conflict and 36 call / 329 pointer targets without entries
remain audit work.

Data-only coverage becomes 49 units / 50,051 bytes: 22 main units / 21,348 bytes,
22 game data-module units / 23,905 bytes and five trial units / 4,798 bytes.
Main initialized .data is 20,621 bytes; its other section counts are unchanged.
Handwritten assembly, humanisation of the remaining drafts and ordinary-play
coverage are unchanged.

Required ./dev.sh ./Build check-all passes all thirteen images; ./dev.sh ./Build
test passes 36 repository tests and 273-file Python lint/format. Geometry retains
2,752 wrapped-clamp cases, two sets of 345 lengths, 304 cosine, 336 movement,
345 direction and 924 distance/direction cases. AI helpers retain 392 movement,
216 range, 63 alert, 208 command and 51 chase cases. Trial engine retains all
1,905 cases with its existing supplied boundaries. Generated compiler probes,
comparisons, inventories and logs stay ignored in .build/sdk-trig-20261125 and
.build/fixtures. No sibling repository is modified.

Continue the main game/engine matching gaps and source data/type evidence, then
the remaining executable/module boundaries and SDK/indirect-call audit. The
shared math source now supports those consumers without relying on raw SDK
instructions. Broader ordinary-play evidence must use the existing BizHawk
capture/replay workflow. The full multi-image goal remains active.

## Trial menu dispatcher, settings handoff and retained resources (2026-11-25)

Starting from 961d558, five complete trial helpers match 352 text bytes:
FillTrialMenuSpaces (52), GetTrialMenuSprite (96), GetTrialMenuBackground (68),
TrialMenuEntryHook (8) and InitTrialMenuPage (128). The page initializer also owns
its exact seven-entry / 28-byte switch table. Spaces retain whole 0x8140 writes
for odd positive lengths; resource indices remain unchecked, the background is
cached independently of later indices, and the hook remains deliberately empty.

RunTrialMenu at 80052300 is recovered as a complete readable C draft in
nonmatching/trial.exe/menu.c. It emits 2,208 bytes against 2,204 original bytes
with the original 120-byte frame. This is a size difference, not a claim of only
one differing instruction: control layout, address bases and register allocation
also differ. All ten page identities, input/fade loops and terminal branches are
present. Seven page handlers live in menulay.bin; three live in TRIAL.EXE.
The module loader and actual call destinations establish that ownership despite
mapmake.bin sharing the same overlay address. Page bodies remain unrecovered.

The dispatcher preserves the 128-byte retained settings copy, objective-nibble
comparison, ascending record invalidation, placement-reset condition, selected
path copy, mission-mode publication and music/presentation order. Entry 16 keeps
the previous page state. An already-retained terminal page does not return until
a transition occurs. Signed input-repeat/held-exit counters, invalid-pad handling,
blocked exit chords, status-bit promotion, the shorter 2-to-13 fade and the
two-final-presentations exception retain retail behavior. The settings field at
offset 0x74 and record meanings remain unnamed where evidence is incomplete.

check_trial_menu.py runs retail, rebuilt and independently linked complete C.
The dispatcher, placement reset and all five helpers move to a separate arena;
all three switch tables relocate, with their original cached/physical reads
rejected. The combined source table section has 100 bytes: 40 dispatcher, 28
placement, four compiler alignment bytes and 28 initializer. Alignment is not
source-data coverage. Returning SP, GP and saved registers, owned buffers,
callback order and observed input state agree.

The 53 helper cases cover signed/odd lengths, cache retention, full-width indices
and page flags. Another 462 complete sessions execute 29,556 supplied page calls
and 30,306 supplied presentations. These include all ten initial pages and six
terminal choices, outcome/name variants, all seven old/new objectives, signed
reset gates, input narrowing/wrapping, retained pages, five transition chains,
live callback mutations and overlapping selected settings. Twenty-one sessions
execute the actual placement initializer and memset, checking player defaults
and all 1,024 cleared working-cell tags. Actual string formatting/copying executes.
Page handlers, file replies, allocation, image upload, final presentation/fade and
audio/device calls remain supplied. These are CPU/source checks, not ordinary
menu play, memory-card transfer or complete editor integration.

Main game matching probes preceded this work. Natural two-/three-coordinate chase
locals still emit 428 versus 412 bytes. Compiling the attack start, color update
and chase draft together with their preceding exact functions leaves their
existing register/length/frame gaps unchanged. The preceding bodies remain exact.
No forced registers, synthetic locals, compiler patches or altered main source
were retained. These negative results are recorded to avoid repeating them.

Global matching C becomes 971 image-local functions / 510,616 text bytes / 731
units. Trial becomes 375 / 177,484 / 271, plus 1,642 read-only bytes, 4,798
initialized data bytes, 39 complete drafts and six handwritten bodies. Its 420
reviewed entries remain a partial census. Main stays at 484 exact C functions,
including 481 game-region bodies, plus 33 drafts and six handwritten bodies.
Pure data, handwritten assembly and ordinary-play coverage are unchanged.

Required ./dev.sh ./Build check-all passes all thirteen images; ./dev.sh ./Build
test passes 36 repository tests and 274-file Python lint/format. The placement
regression retains 320 scalar/objective, 168 alias and 96 live-clear cases plus
42 complete reset/map-decoding/actor-setup sequences with its existing supplied
boundaries. SOURCES.md records addresses, caller evidence and read-only reference
revisions. Generated disassembly, m2c output, compiler
probes, fixtures and logs remain ignored under .build/trial-menu-20261125,
.build/main-types-20261125 and existing fixture directories. Continue main
game/engine draft matching and type/data evidence, the remaining trial/menu
boundaries and the full-image SDK/indirect-call audit. Ordinary-play verification
still follows the existing BizHawk capture/replay workflow. The goal remains active.

## Event resource layouts and map-selection data (2026-11-25)

Starting from 333630c, two event data units replace another 632 raw initialized
bytes with readable C. story_texture_data.c owns six character texture regions
and four sprite origins as one 64-byte allocation. Existing linker views retain
their offsets; clothing slot six intentionally reads the first two sprite origins
as a character region. story_map_data.c owns all 142 resource/map pairs / 568
bytes in their original lexical resource order, without adding a sentinel.
The existing source consumers and their matching status remain unchanged.

check_story_resource_data.py compiles eleven complete consumer bodies separately
with the normal overlay flags, then links them and both C data units into an
independent arena. The original cached/physical table ranges are poisoned during
execution; reads and writes there are rejected. The fixture transfers authored
input and neighboring state into the relocated arena before a call and maps its
resulting state back only after the call for existing full-buffer comparisons.
Live callback mutations target the corresponding relocated field. Ordered reads,
including values and widths, agree across retail, rebuilt and independent C.
This fixture mapping is not a game-side table copy or a replacement algorithm.

The existing 719 resource cases and twelve-call retained sequence pass with
relocated data. An additional 1,140 map cases cover every original record, four
full-width spellings of each signed-short argument, authored signed map values,
an earlier duplicate and an explicit following-row match beyond the 142 entries.
Another 150 resource cases use the exact retail layout across all six character
and four sprite slots, nested archive uploads and clothing fallback. Another
1,408 face-decoder cases cover retail/authored origins, signed block arithmetic,
descriptor aliases/retention and slots extending into sprite/neighbor storage.
Real formatting, bundle/TIM parsing, model/allocator code and sprite setup execute;
file acquisition and GPU upload/sync remain supplied. No rendered scenes,
ordinary-play or disc-transport evidence is added.

Before this recovery, six untouched main drafts were compared under the pinned
2.8.1 and 2.7.2 compilers. The older compiler resolves none: chase grows 412 to
416, attack entry 1,596 to 1,628, color loader 292 to 296, preparation 888 to 904,
clamp stays 40 against 36, and fragments grow 1,720 to 1,736. The existing game
compiler profile remains unchanged. Separating archive/model resource locals also
leaves the event object's seven register differences and character's 928/940-byte
gap unchanged. None of those probes replaces a tracked draft.

All thirteen images pass check-all; test passes 36 repository tests and 275-file
Python lint/format. The original resource checker also retains all its cases and
the carried sequence after its optional prebuilt-machine entry was added.
Global C text remains 971 functions / 510,616 bytes / 731 units. Data-only coverage
becomes 51 units / 50,683 bytes, including the event module's new two units / 632
bytes. Main's 33, event's four and trial's 39 complete drafts remain nonmatching;
handwritten assembly, inventories and ordinary-play coverage are unchanged.

SOURCES.md records data extents, hashes, callers and read-only sibling revisions.
Generated compiler comparisons, fixture binaries and logs remain ignored under
.build/main-compiler-20261125, .build/story-resource-scope-20261125 and
.build/fixtures/story_resource_data. Continue main game/engine matching gaps,
event scene integration and the remaining executable/module source and data
ownership, followed by the full SDK/indirect-call and ordinary-play audits.
The complete multi-image goal remains active.

## Trial pause-image rendering and mission callers (2026-11-25)

Starting from 3947dee, DrawTrialPauseImage at 8004c510..8004c66c now matches
all 348 bytes in readable C, with the original 96-byte frame and normal compiler
flags. RunTrialMission calls it at 80049de8 and 80049df8 for the pause and quit
images. GAME's recovered mission loop contains the corresponding inline pixel
expansion; the trial helper retains its full-width caller-supplied centers.

The new checker executes retail, rebuilt and separately linked complete source.
Its 267 scalar cases cover all four TIM mode bits with palette-bearing inputs,
zero dimensions, unsigned-width boundaries, zero/bit-15-only/opaque colors,
full-width coordinate wrapping and signed framebuffer pages. A zero width with
positive height still reads and potentially uploads one pixel per row. Eight
live cases mutate dimensions, the framebuffer page, source pixels and palette;
the two cached data pointers deliberately ignore later descriptor replacements.
Actual SDK TIM parsing runs; final pixel upload and synchronization are supplied.

Six full mission sessions execute the real helper twice each across resume,
quit and held reset on both framebuffer pages, retaining 920 presented frames.
Their two authored TIM buffers, complete existing mission state, upload order,
coordinates, colors, guards and returning ABI agree. Resource acquisition,
simulation, other drawing and device calls retain the mission fixture's supplied
boundaries. This is CPU/source integration, not rendered or ordinary-play evidence.
The unchanged mission regression passes 330 helpers, 94 complete sessions /
26,356 frames and 154 boundary/live-handoff cases after its existing independent
source construction was factored into a reusable function.

All thirteen images pass check-all; test passes 36 repository tests and 276-file
Python lint/format. Global exact C becomes 972 image-local functions / 510,964
text bytes / 732 units. Trial becomes 376 / 177,832 / 272, with 421 reviewed
partial-census entries. Main's 484 matches and 33 drafts, trial's 39 drafts,
data ownership, handwritten assembly and ordinary-play coverage are unchanged.

The main unresolved-reference review reconfirmed the existing classification;
it did not identify new game functions. Seven ordinary event-object lifetime,
scope and type rewrites retain its seven register differences; a separate loop
index makes eighteen differences. No such probe replaces tracked source. The
remaining trial effect/item gaps include unreferenced empty bodies whose names
and ownership remain unresolved, and the 420-byte mission/editor outer dispatcher
is still raw. Next continue main matching, trial mission/editor handoffs and the
remaining executable/module and SDK/indirect-call audits. Probe/disassembly,
fixture and verification outputs remain ignored under .build. The goal is active.

## Trial session dispatcher and menu-resource lifetimes (2026-11-25)

Starting from 87bc5c0, the complete RunTrialSession dispatcher and eight resource
helpers now match 1,056 text bytes. Two font helpers add another 132 bytes; the
loader's two-RECT local initializer owns sixteen read-only bytes. All eleven
functions use normal pinned GCC 2.8.1 flags and match their complete original
boundaries. The dispatcher preserves a short state variable and full-width menu
reply, while editor and mission replies narrow to signed short. Editor playtests
always restore the mapmake overlay and menu resources, regardless of mission
result. Selected missions repeat on nonzero results, then update records and
return through menu mode three on zero. Character overrides read the live signed
option after resource release and retain its original byte truncation.

Menu loading reinitializes graphics, presents, loads menulay, reports the original
progress steps, initializes images/fonts, sets the two font regions and starts
previews. Editor restoration omits the progress calls. Font acquisition is cached;
release clears its archive/range pointers only when the archive was nonnull and
retains the glyph count. Image/preview cleanup order and both called empty session
hooks are preserved. Font selection keeps unchecked wrapped indexing and relative
32-bit address arithmetic. Its first word is cached before potentially aliasing
pointer stores. The region copy retains the original twelve-byte copy followed
by a fresh final-word read, including overlapping and unaligned inputs.

check_trial_session.py separately links the new source units and relocates the
initializer, rejecting reads of the original constant. Retail, rebuilt and source
agree on 25 font selection/alias/copy cases, twenty cache/resource cases, 164
complete dispatcher scenarios and seven live character/map handoffs. Six further
sessions call the actual complete mission draft and actor helpers, retaining
1,962 presentation calls across selected play and editor playtesting. Menu/editor
responses, mission reset, resource acquisition, preview/image construction and
other existing mission/device boundaries remain supplied. These checks do not
prove actual overlay transport, rendered output, ordinary play or complete source
recovery of the supplied helpers.

The existing menu regression retains 53 helper cases and 462 sessions / 29,556
page calls / 30,306 supplied presentations. All thirteen check-all images pass;
test passes 36 repository tests and 277-file Python lint/format. Global matching
C becomes 983 image-local functions / 512,152 text bytes / 736 units. Trial is
387 / 179,020 / 276, with 1,658 read-only bytes and 432 partial reviewed entries.
Its 39 drafts, main's 484 exact bodies / 33 drafts, data-only ownership,
handwritten assembly and ordinary-play coverage are unchanged.

The startup caller at 80059748 establishes the dispatcher entry. Trial startup
at 800595f8 branches to game initialization at 8005967c, which ends at 80059770;
this game code follows the executable entry address, so that address must not
be treated as the end of game code in the future full inventory. The next font
range consumer at 80057b78 remains raw, as do image/preview/card work and the
map editor's complete controller. SOURCES.md records caller, type and reference
provenance. Generated disassembly, compiler probes, fixtures and logs remain
ignored under .build/trial-session-20261125 and .build/fixtures. Continue main
matching gaps, trial startup/editor integration and the remaining image, data,
SDK/indirect-call and ordinary-play work. The complete goal remains active.

## SDK angle source, quantized tables and main patrol consumers (2026-11-25)

Starting from 66784b0, the complete ratan2 routine now has a shared readable SDK
C draft for GAME and TRIAL. All 372 original bytes normalize exactly with T1's
RATAN body after three internal jumps and two table HI/LO pairs are accounted for.
The following twelve alignment bytes are excluded. The default compiler produces
380 bytes; an ordinary older-compiler probe also differs. No profile, padding,
register constraint or instruction patch is added, and no original text is replaced.

The ratio table now has exact C ownership in both images: 1,025 signed shorts /
2,050 bytes each. All entries equal T1's table, including 189 values that differ
from a naïve rounded atan formula. The source retains signed loads, wrapped
INT_MIN magnitude conversion, the numerator-mask scaling choice and signed
quotient. Zero/zero bypasses the table. Zero paired with INT_MIN in either order
retains the original division trap; other extreme inputs remain unchecked.

check_sdk_atan.py executes retail, rebuilt and separately linked complete C with
the source table relocated and original cached/physical table reads rejected.
Both retail and authored signed tables pass 70,852 angle, 2,232 direction and
3,072 distance/output-alias scenarios across the two images. Lookup indices/values,
returning ABI, output ordering, retained buffers and guards agree. Both exceptional
pairs are included for each image/table. Actual SDK square-root instructions use
the existing bounded GTE leading-zero model; no angle reply is supplied.

The main patrol-input/program bodies are linked alongside the draft and direction
consumers. Existing 1,187 route and 24 wrapper cases pass all three lanes, including
whole actor/thinking/route/global state and the relocated ratio table. The shared
patrol snapshot comparison now checks every machine, preserving its old two-lane
behavior. Source entry observation confirms actual execution. The known Unicorn
memory-write hook issue also occurs on the original wait-counter delay-slot store;
patrol therefore uses full state/guard comparisons instead of that hook. Action
changes remain supplied. This does not add navigation physics or ordinary-play
capture/replay evidence.

Exact C text remains 983 image-local functions / 512,152 bytes / 736 units. Main
remains 484 matching C and 33 game drafts, plus one newly reviewed SDK draft.
Its SDK census remains 449 provisional entries, now four reviewed / three exact.
Trial's partial census becomes 433: 387 matching C, 39 game/engine drafts, one
SDK draft and six handwritten functions. Pure-data coverage becomes 53 units /
54,783 bytes: main has 23 such units / 23,398 bytes and trial six / 6,848. Main's
initialized .data total is 22,671; its read-only/small-data coverage is unchanged.

All thirteen images pass check-all; test passes 36 repository tests and 278-file
Python lint/format. The existing geometry suite also retains 2,752 clamp cases,
345 length cases at each of two entries, 304 cosine, 336 movement, 345 direction
and 924 distance/direction cases. SOURCES.md records addresses, full comparison,
caller semantics, reference revisions and fixture limits. Probe/disassembly and
verification output remain ignored under .build/sdk-engine-20261125.

The file-pack loader review reconfirmed its eight stack-frame differences and
32-versus-112-byte frame; no unsupported storage is added. Continue main engine
matching, remaining SDK/data and indirect-call ownership, trial/editor and all
other executable/module recovery, then existing ordinary-play validation. The
complete multi-image goal remains active.
