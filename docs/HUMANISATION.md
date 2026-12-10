# Humanisation review

All 1,501 currently inventoried game C instances have byte-matching source.
The 20 reviewed handwritten instances remain separate; SDK/CRT recovery is
outside this review. The source-review census now covers all those C instances,
with the two explicit source-form debts below still open. Matching coverage and
review coverage remain distinct from accepting those forms as finished.

TRIAL's authored main after CRT startup is now recovered and included through
an explicit disjoint game range. All five executable startup transfers resolve
to matching game main functions. This closes that specific inventory omission;
the boundary ledger records preserved libraries, assets and unexplained gaps.

The manifest currently owns 1,323 distinct game C files and six distinct assembly
files. Shared `.inc` implementations and public headers belong to the review
alongside their C callers. Of the C files, 744 contain owned functions and 579
are data/storage-only. These counts describe the scope; the two source-form
debts are not counted as finished humanisation.

The [boundary review](BOUNDARIES.md) separates preserved libraries and artwork
from the remaining unexplained interobject storage.

The final reconciliation records all 1,135 function-bearing image units. Its
starting partition was 1,309 function instances with per-function notes, 129
covered by explicitly scoped subsystem reviews, and 63 receiving a fresh
read-through. Shared-source instances are counted separately by image. Missing
standalone notes were not treated as proof of unfinished source, and changed
callers outside a review's stated scope were not automatically counted.
The final read-through covers small item/map/HUD helpers, trap queries, mission
reset/placement/checksum routines, the new trial main, the shared equipment
initializer and retained empty/zero-return entries. Their complete empty bodies
are intentional; no unsupported semantic names or parameters are invented.
Current hashes and the per-unit index are in
`.build/final-review-census-20261211/`. This reconciliation adds no functions or
storage and does not close either source-form debt.

## Reviewed increments

- Mission item unlock placement: separate names distinguish the absent record
  marker and packed coordinate bias. A scalar decoder exposes the 1,000-unit
  cell centers; the unavailable-stock gate and independent Tatsumaru/Secret
  Harbor bonus record are explicit. The unchecked index comparison, callback
  order, live map read and unwritten vector word remain. All 440 text bytes
  match, without adding functions, source owners or storage.

- Trial trap helpers: the selected-target flag, grid dimensions and stored
  collision units now have consistent names. The nearest-target routine keeps
  its strict tie rule and reuse cases. Surface tagging and coverage preserve
  ordered probe arithmetic, strict bounds, first-match returns and the seven-bit
  action index. Three functions retain all 852 text bytes without new ownership.

- Trial mission checksum: the typed file_id member replaces the raw 0x200
  offset. Named sample lengths expose the seventeen metadata words through
  password and eight words from each of the first/last placements. The seed,
  unsigned wrapping, loop order and omitted record/terrain/patrol regions stay
  unchanged. All 96 text bytes match; no functions or storage are added.

- Unidentified editor storage: the 356-byte zero interval between the resource
  handles and model archives has an opaque byte-array owner. No recovered
  consumer supports original types, object boundaries or a semantic name.
  This records the physical extent without presenting a guessed structure as
  recovered meaning. One new C file owns 356 initialized bytes, with no new
  functions or BSS.

- Ordering pages: each of the two active 2,048-tag lists has a preceding
  64-byte interval. A shared page-storage record pairs the opaque prefix and
  tags, replacing the flat array that began at the first active tag. The two
  page origins remain 2,064 tags apart; no prefix clearing or access is added.
  Five existing owners gain 320 external BSS bytes, with no new C files,
  functions or file-byte credit. The original prefix types and purpose remain
  unknown, and the paired representation is a layout inference.

- Retained menu byte sequence: MENU, SAVE and TRIAL share one 42-byte source
  definition, adding 126 initialized bytes and one distinct C file. The neutral
  name records the repeated byte order without assigning a glyph/item role or
  claiming the original declaration's extent. No new consumer is added, and
  the following zero bytes stay separate. Its purpose remains unknown.

- TRIAL startup: the authored main initializes the game subsystems, clears the
  left 960 columns of VRAM, runs the trial session and hands off to MENU.EXE.
  It owns 244 code bytes, the separate twenty-byte menu path and eight-byte
  rectangle previously left outside source ownership. The CRT's jump and all
  five executable startup transfers were inspected statically. Reporting keeps
  the intervening CRT excluded and now counts this additional game function.

- Retained standalone labels: MENU and SAVE now share TRIAL's eleven-entry
  label table and pooled long/short Shift-JIS strings. The copy label aliases
  the card-message catalog, and both none entries share one literal. Two image
  instances add 256 initialized bytes without new functions or distinct C
  sources. No new menu behavior or caller is introduced.

- Retained controller mappings: MENU, SAVE and boot share GAME/TRIAL's complete
  four-table definition. All five original 240-byte tables agree exactly; three
  previously unowned alternate mappings per host add 540 initialized bytes.
  Their existing input paths still select the default map. Removing the
  redundant default-only wrapper reduces the distinct C-source count by one;
  no functions or input behavior are added.

- Editor auxiliary vectors: the two sixteen-byte resident intervals gain
  neutral VECTOR owners. Fresh-entry XYZ writes and untouched pad words remain;
  no recovered reader establishes another role. Symbol bindings now live with
  the resident owners. Two C files add 32 external BSS bytes without function
  or initialized-file-byte credit.

- Card-settings cache storage: both 2 KiB intervals gain typed owners. Sixteen
  record-sized slots represent each physical extent; only fifteen directory
  entries have recovered scan/compaction use. The final 128 bytes keep their
  unknown role, and public externs remain unsized. Transfer offsets, publication
  timing and every existing list limit remain unchanged. Two C files add 4,096
  external BSS bytes without function or initialized-file-byte credit.

- Trial terrain storage: groups, definitions, source-model pointers and editor
  face copies own their complete intervals with inferred extents of 36/64/64/44
  records. Shipped input reaches 35 groups, 63 models and 39 faces; these remain
  usage observations, not proof of original array declarations. Public externs
  remain unsized. Model-count group scanning, source counts, unchecked copies
  and teardown behavior are unchanged. Four C files add 1,232 external BSS
  bytes and 1,232 initialized module bytes, without new functions.

- Actor registry and layout-error storage: two repeated 144-byte registry
  intervals use 36-pointer owners, while the message buffer owns its separate
  256-byte interval. These are storage-layout inferences, not recovered original
  logical limits; public declarations remain unsized. Activation's 36-entry
  groups corroborate the registry extent, but shipped layouts only establish
  usage through 32 actors before cast filtering. Unchecked append/formatting
  and counted traversal remain unchanged. Two C files add 544 external BSS
  bytes without function or initialized-file-byte credit.

- Trial resource-path workspaces: three repeated 64-byte intervals now have
  char-array owners, ending at independently addressed objects. T2 local path
  buffers and T1 theme/mission loaders corroborate this inferred source extent;
  formatting calls alone do not prove it. Unchecked formatting is unchanged.
  Three C files add 128 external BSS bytes and 64 initialized module bytes,
  without additional functions. This supersedes the earlier unsized-path
  decision, while actor, terrain, face and card-settings bounds remain separate.

- Shared camera views: eight actor/camera casts use the existing typed view
  helpers through the public interface. Twelve-byte triples and the neighboring
  fourth word of full VECTOR copies are explicit; overlapping initialization
  stores retain their order. Four direct look casts remain after measured code
  differences. Eleven affected units retain 17,612 text and 32 sdata bytes, with
  no new function/source/storage coverage.

- Opaque fields: the table below records the remaining header members' actual
  clearing, copying and interpreted readers. EVT/mission metadata supports
  keeping unknown file fields explicit, including nonzero bytes in thirteen
  shipped trial-file tails. Comments add no invented meaning or layout change;
  function/source/storage counts are unchanged.

- Natural record alignment: eleven dummy fields in eight actor/effect/save/menu/
  map types are removed while all 139 retained member offsets and sizes stay exact
  under the pinned compiler. The weapon table omits 153 explicit padding zeros;
  both 5,508-byte definitions keep their data. Whole-object copies/checksums
  retain the same extents. The byte before the packed trial map stays explicit
  because its following byte array does not provide alignment. No coverage or
  storage is added.

- Retained TRIAL marker colors: the six RGB/code records agree exactly with
  GAME and follow the same six position pointers. One shared initializer keeps
  GAME's 440-byte data unit and extends TRIAL's owner from 24 to 48 bytes. This
  recovers 24 file bytes without adding a renderer, functions or distinct C files.
  The nearby unidentified rectangle/byte sequence remains separate.

- Campaign map coordinates: named 1,000-unit layout coordinates, ordinary
  sixteen-unit cells and Gohda Castle's six-unit Y layers connect loaders, cache,
  streaming and visibility. Signed/unsigned shifts and narrowing remain distinct.
  A typed translation-vector helper matches; direct matrix indexing loses eight
  bytes and is rejected. Seven functions retain 18,796 text bytes, with no new
  function/source/storage coverage.

- Menu/editor feedback: six shared cue names replace 239 literal selections in
  41 source units, covering confirmation, cancellation, two cursor cues and
  rejected/applied edits. Each original cue and caller-selected bank remains;
  names describe feedback roles, not sample identity. Units retain 74,176 text,
  956 rodata and 21 sdata bytes. No additional complete function review, source
  ownership or storage coverage is claimed.

- Terrain scratchpad: one typed vertex/face view replaces the independent fixed
  addresses. BuildTrialTerrainChunk retains all 4,536 text and sixteen sdata
  bytes. Texture-animation/scroll, trial-cell and story-motion opaque fields
  now describe their observed clearing/copying and lack of interpreted readers;
  no semantic name or original intent is invented. Counts/storage are unchanged.

- Trial chunk coordinates: shared dimensions connect local tile centers/corners,
  chunk bounds, world placement and object-lighting neighbors. Vertical terrain
  levels retain a separate unit, and signed coordinate arithmetic plus the
  asymmetric lighting boundary at 27 remain unchanged. Four functions retain
  6,212 text bytes; related units retain 56 initialized bytes. No new function,
  source or storage coverage is claimed.

- Terrain coordinate units: the shared query/ray code and trial collision builder
  name the ten-world-unit storage scale. Tile, height and chunk-cell dimensions
  remain distinct, including publication's intermediate half-tile coordinates.
  Signed division/narrowing, short iteration and boundary comparisons are
  unchanged. Six instances retain 7,512 text bytes without new coverage/storage.

- Trial world-grid coordinates: named cell size, outer center offsets and height
  steps connect mission placement/patrol generation with editor scene, route and
  cursor positions. Half-scale editor shifts/model scale stay distinct from full
  mission coordinates; underground signs, short narrowing and icon-offset order
  remain. Five functions retain 6,180 text bytes and the scale unit retains 32
  data bytes, without additional function/source/storage coverage.

- Story texture modes: shared names connect fixed/remapped model coordinates,
  negative costume-archive upload modes and object texture reuse. The saved
  character cases name Rikimaru/Ayame while preserving the default Tatsumaru
  route. Existing catalog extents now agree in public declarations. Three
  functions retain 5,148 text bytes and the name tables retain 3,553 initialized
  bytes; invalid modes, slot order and the freed temporary-instance reads remain.
  No additional function/source/storage coverage is claimed.

- Story-map identities: all 142 resource/map pairs use verified map names and
  shared halfword-field/stride/count constants. Original EVT headers agree with
  the table, and E52/E53 captions identify map 20's Sea Battle briefing role.
  Map 7 remains unidentified. The unbounded lookup retains 80 text bytes and
  its table retains 568 data bytes. A typed record view changes instructions
  and is rejected; comment-only map-table updates add no coverage.

- Actor alert predicate source review: typed inline predicates change GAME
  from 6,288 to 6,504 bytes and TRIAL from 6,292 to 6,268 bytes. Boolean/control
  lowering differs, so the matching macros remain. No new coverage or source
  change is claimed, and the separate trial radar source-form debt stays open.

- Camera vector views and wall probes: typed helpers replace eye/look macros;
  smoothing fields name the distance shift and narrowed prior displacement.
  World-axis probe bits explain the diagonal fallback after zero cardinal push.
  Six changed instances retain 4,704 bytes; their units and push tables retain
  5,312 text/128 rodata bytes without new coverage or storage.

- Campaign phase exceptions: 25 identities connect original next links with
  camera, terrain/layout, audio, actor and scoring branches. Resource IDs and
  the broad signed >93 boundary remain separate. Fifteen changed instances
  retain 39,756 text and 156 rodata bytes; campaign tables retain 4,210 bytes.
  TRIAL's unchanged ready branch adds no review credit; counts/storage are stable.

- Campaign resource substitutions: model names identify their Labor Shortage/
  Secret Harbor selectors; Tatsumaru's event replacement names the seven styles.
  Signed/unsigned map predicates, all-slot replacement and event bytes remain.
  Two functions retain 7,112 text and 24 rodata bytes; affected table/string units
  retain 2,202 initialized bytes without additional coverage or storage.

- Trial terrain views: the shared renderer interface now names normal/cutaway/
  hide-raised selectors across chunk construction and editor control/drawing.
  Invalid nonzero views and signed cycling retain their behavior. Six functions
  retain 15,156 text bytes, plus 197 rodata, 16 sdata and 22 state bytes, without
  additional coverage or storage.

- Camera anchor geometry: shared names connect ordinary/Tatsumaru anchor heights
  while preserving the distinct chase-mode and first-person water selectors.
  First-person forward offset, view half-span and vertical probes are explicit.
  Four GAME/TRIAL instances retain 5,616 bytes without new coverage or storage.

- Trial shade lookups: names distinguish corner-cache offsets and shade-channel
  indices from face levels. Bank/kind/level metadata and surface-action tests
  retain their unchecked/partial-mask behavior. A typed helper emits different
  code and is rejected. Two functions retain 5,456 text bytes and related tables
  retain 244 data bytes, without new coverage or storage.

- Screen-blend layout and inputs: a typed packet/rectangle scratch view, shared
  coverage/cell dimensions, corner count and delay step clarify the renderer.
  Thirty callers name the uniform pattern; invalid patterns retain old cells.
  Twenty-one units retain 32,888 text and 220 switch-data bytes, without new
  function/source/storage coverage.

- Visibility scratchpad views: typed 308-byte map and 16-byte object layouts
  replace independent address casts. Point pads, TRIAL's unread extent writes,
  repeated limit loads and projection/return order remain. Four GAME/TRIAL
  instances individually retain 8,208 bytes without new storage or coverage.

- Campaign map consumers: verified identities replace map literals in gameplay,
  weather, streaming, rendering and exploration/item tables. Signed ranges,
  coordinate triggers and RNG order remain. Thirty-eight GAME units retain
  86,000 text, 948 switch-data and 660 initialized bytes; shared TRIAL branches
  are unchanged. This deepens existing reviews without adding coverage.

- Campaign map identities: mission links and original briefings/title assets
  establish 22 map names across sequence, title, rendering and actor-cast tables.
  Rows 7/20 remain unnamed; event/menu/title-image indices retain their distinct
  domains. Four data-only units retain 7,634 bytes, without new coverage.

- Trial map identities: twelve original menu labels connect map tables and
  menu/mission/editor/narration code. Static preset records confirm the unlock
  base of four; range and invalid-index behavior remain. Eleven units retain
  13,420 text, 338 switch-data and 1,545 initialized bytes, without new coverage.

- Input history and commands: shared slot/expiry/sentinel names connect decoding,
  recognition, injection and actor callers. Source explains changed nonzero
  insertion, exact expiry, first-match/single-slot consumption and analog/digital
  coexistence. Twenty-five units retain 29,692 text, 1,076 switch-data and 480
  table bytes, without new function or storage coverage.

- Campaign patrol actions: a typed packed-halfword/turn-byte union replaces raw
  stores while preserving the unread high byte and 12-byte waypoint layout.
  Home-point termination uses the existing wait sentinel. Two functions retain
  1,548 text bytes; TRIAL's distinct direction policy and prior coverage remain.

- Texture timing: frame count, next frame, countdown and reload delay names
  distinguish displayed frames from queued updates. Scrolling's startup phases,
  extra handoff increment and byte wrap remain. Ordinary rectangle/dimension
  copies change instructions, so the packed word copy remains explicit. Nine
  instances retain 12,200 text and 108 switch-data bytes, without new coverage.

- Menu button prompts: original artwork identifies packed icon/label codes,
  distinct from controller input masks. Names connect all callers to the shared
  renderer's nibble fields, frame counts and spacing. Release/preload/omission,
  unchecked indices and missing-second suppression remain. Thirty-one affected
  units retain 58,456 text and 972 switch-data bytes, with no new coverage credit.

- Difficulty ordering: the original 易/平/難 artwork establishes saved
  easy/normal/hard 0/1/2 and gameplay 3/2/1; TRIAL explicitly selects normal.
  Separate names connect menu/defaults and gameplay consumers. Runtime zero,
  invalid saved options, signed comparisons and unchecked indices remain.
  Thirty-seven directly affected units retain 73,168 text, 874 switch-data and
  246 initialized bytes; no new function or storage coverage is claimed.

- Motion/attack record fields: clip_id distinguishes the loaded animation ID
  from the action key, and steering_end names its exclusive frame bound. Five
  affected units retain 17,096 text and 184 switch-data bytes; only five of their
  eighteen functions receive naming changes. Layout, sentinel and failed-lookup
  behavior remain, with no new source/storage coverage.

- Projectile sound roles: named impact/body-hit/clash, grapple, caltrop and
  blast cues reflect their callers while retaining filters, repeats, alerts,
  timing and cleanup order. Seventeen affected units retain 16,504 bytes; three
  unedited launcher instances receive no new review credit. No source/storage
  coverage is added.

- Voice and stealth-event fields: taunt/exertion cues, blood part/turn fields
  and control masks have names. Attacker absolute cues remain distinct from
  equal-numbered actor voices; the dispatch threshold is explicit. Eight
  instances retain 37,856 text and 944 switch-data bytes, with 1,640 unchanged
  event-table bytes. Earlier reviews overlap; no new source/storage credit.

- Special attack/taunt clips: 21 verified clip names connect controller checks
  to ten motion-registration sources, preserving shared catalog users and the
  explicit Kagami F5 identity boundary. Four controller instances retain 16,048
  text and 312 switch-data bytes; affected tables retain 21,816 data bytes.
  Frame, swap, RNG, projectile and combo policies remain. No new coverage,
  functions, C sources or storage are claimed.

- Trial collision footprints: seven geometry masks connect object cutouts,
  raised surfaces, queries, neighbor extension and the rectangle table. Edge
  clipping names row/column bits while preserving all mask operations and
  signed narrowing. Three functions retain 2,632 bytes and related tables retain
  80 bytes; earlier coverage overlaps, with no new source or storage credit.

- Trial packed maps: shared index/rotation field names connect encoding,
  decoding and editor rotation. The decoder names its placement-surface mask;
  unmasked packing, truncation, placement overwrites and brush-update policy
  remain. Three functions retain 3,152 bytes without new coverage or storage.

- Weapon attachment timing: clip IDs and exact swap frames have distinct names;
  all 22 entries connect to draw/sheathe registration catalogs. First-match,
  sentinel, duration fallback and zero-frame behavior remain. Two instances
  retain 5,044 text and 128 switch-data bytes, with two unchanged 92-byte tables.
  Typed helper forms change loads or scheduling, so the matching loops remain.
  This deepens earlier reviews without new function/source/storage credit.

- Terrain consumers: named partial class-bit tests distinguish blocker/water
  masks from submerged-class equality and preserve GAME/TRIAL grapple policy.
  Camera height selection names its unsigned water-action interval and character
  exception. Nine instances retain 21,608 bytes; no new coverage is claimed.
  Static MCD headers establish varying unread values, not their meaning, so
  unknown00 remains explicit. The trial radar source-form debt is unchanged.

- Mission map and rice markers: grid dimensions and exploration-row stride
  connect rendering to the original clamped/inclusive updates. Five rice slots
  and the following player slot share names across placement, reset, drawing
  and resurrection. Reveal input uses normalized button names while retaining
  its unchecked final mask. Ten affected units retain 9,796 text and 480 data
  bytes, overlapping earlier reviews without new coverage credit.

- Collision scratchpad: a typed union exposes the shared matrix/position region
  and derives the following 64-entry index list's address. Both existing
  instances retain 1,976 text bytes, with compaction, disabled stale contacts,
  transform/pair order and boundary behavior unchanged. No new storage or
  function coverage is claimed.

- Object resource filename helper: typed extraction preloads every filename
  pointer and changes the branch/register structure, reducing the loader from
  4,136 to 4,036 bytes. The existing explicit-operand macro remains; no source
  or coverage change is credited.

- Trial card limits: distinct block, directory, prefix and filename-cache
  constants connect the save lists, transfer filters, filename creation and
  cache compaction. Six functions retain 16,868 text bytes, with related data
  and 720-byte filename storage unchanged. Earlier reviews overlap; the
  progress-save source form and card-settings capacity remain unresolved.

- Actor layout copy views: import/export and mission loading retain byte-buffer
  interfaces and type-derived offsets. Typed layout fields remove the original
  aligned/unaligned array-copy branches; export also changes its start-vector
  copy. Explicit buffer names/comments explain the retained form. Three
  functions retain 2,268 text bytes, overlapping prior layout/resource review.

- Loot and mission targets: named six-column/fixed-amount fields preserve the
  inventory clear, rice-first RNG, zero-amount skips and byte negation. Sixteen
  campaign target rows use verified actor names; zero/default targets and all
  other parameter meanings remain. Resource and editor-reset callers use the
  established names/bounds. Five affected units retain 2,996 text, 28 rodata and
  4,216 data bytes without new function or storage credit.

- Actor registry boundary: the 56 shipped layout files contain at most 31 placed
  actors before cast filtering. Adding the player reaches 32, so these assets do
  not resolve the main registry's 144-byte neighboring interval. The separate
  local activation groups still hold 36 pointers; no new capacity is inferred.

- Actor catalog identities: 57 additional names connect verified Japanese
  editor labels, model/equipment registrations, mission casts and loot rows.
  Shared editor aliases keep the selected-player placeholder separate. Office
  ninja loadouts reverse between GAME/TRIAL; the spear-knight label names an
  axe attachment, so those IDs retain explicit ambiguity. Twelve affected units
  retain 22,908 text, 1,069 rodata and 10,703 data bytes without new source,
  function or storage credit. Gameplay callers receive identity names only.

- Weapon equipment slots: named visible/alternate model slots connect 131
  model-bearing table records to drawing, draw/sheathe policy and per-clip swaps.
  Collision records remain independent of visible slots; paired swaps retain
  secondary-before-primary ordering. Fourteen affected units retain 50,416 text,
  1,056 switch-data and 11,016 table bytes. Earlier controller/data reviews
  overlap; no new functions, source or storage are added.

- Record bit helper: both typed extraction forms change register allocation,
  losing the input kill-count spill and emitting 1,244 instead of 1,264 bytes.
  The existing macro already exposes its operands and remains unchanged.

- Civilian actor category: mission population/defeat scoring establishes the
  shared 0x60 name, including its armed ninja variants. Selection, body dragging,
  stealth, death and GAME/TRIAL AI retain their distinct category policies.
  Lookup and teleport now explain their differing health/state/visibility tests;
  the carry threshold still rejects all higher groups. Sixteen affected units
  retain 26,208 bytes, overlapping earlier reviews with no new coverage credit.

- Trial file views: card-title offset/copy widths derive from existing types,
  retaining the 64-byte cross-field read. The editor shares the verified fog RGB
  offset with GAME and names the water/whirlpool cursor bits. Two reviewed
  functions retain 2,188 bytes; two GAME loaders receive constant naming only.
  Editor scratch aliases, palette timing and cursor/placement ordering remain.
  No new function or storage credit is added.

- Story letterbox clearing: named buffer rectangles derive the existing 16 KiB
  allocation and descending 4,096-word clear. Repeated allocations, upload/sync
  ordering, transition gates and playback scheduling remain. Typed extraction
  changes size or register/addressing choices, so the explicit-operand macro
  stays. This revisits the 2,476-byte controller without new coverage credit.

- Fragment UV sampling: a typed pointer helper replaces the random edge macro
  in both GAME/TRIAL initializers, retaining 3,440 bytes and 152-byte frames.
  Endpoint reads stay after each RNG call, and all six stores still overwrite
  triangle.u0. Face distribution, unused midpoint, random-call order, narrowing
  and basis construction remain. No linked functions, sources or storage are
  added; earlier fragment review overlaps.

- Object drawing range: three renderers share a typed axis-range helper, retaining
  4,076 bytes. GAME static drawing retains its expression macro because inlining
  changes registers. All four name their culling limits and retain 6,172 bytes,
  including GAME/TRIAL differences in range arithmetic, pitch gates, collision
  registration, model mutation and flames. No linked functions, C sources or
  storage are added; previous object reviews overlap.

- Mission/story map loading: typed four-byte records replace halfword index
  arithmetic; header size, fog RGB offset, objective gates and story override
  destinations have names. Static disc formats support the views. Both loaders
  retain 7,788 bytes and their unsigned/narrowed coordinate arithmetic, differing
  region endpoints, sequence exceptions, residency and pack/resource ordering.
  Only the low presence halfword and first 256 RGB triples are consumed. No new
  function or storage coverage is added.

- Trial actor setup and patrol fields: named AI registrations expose the idle,
  suspicious, combat and search choices; setup roles remain distinct from kind
  categories. Shared command masks connect editor writes and icons to mission
  waypoints and animation-loop waits. Eleven instances in nine sources retain
  9,296 bytes. Route/Kiku priority, parity choices, target/motion overrides,
  unchecked indices, stale fields and preview/editing behavior remain. This
  deepens earlier actor/editor reviews without new function or storage credit.

- Map drawing and visibility: named background pitch rows, flicker palette and
  model/page-owner sentinels connect rendering to residency. Six renderer
  instances retain 8,960 bytes, including the unchanged screen and distance
  helpers. Nearby-index wrapping, local/published Y-clamp differences, culling
  thresholds, palette RNG/draw order and background-blue behavior remain.
  Independent phase locals lose a saved register, so the original shared work
  locals remain. Five loader/cache/storage instances receive sentinel names only.
  No new function or storage coverage is added.

- Trial object tables: twelve-entry model-pointer and definition arrays own both
  complete 48-byte intervals before the map layout. Themes 2/3 actually fill all
  twelve entries; all shipped list/definition/model counts agree, including the
  records selected through CAB loading. One source adds 96 external BSS bytes.
  Unchecked counts, stale tail entries and pre-sentinel definition reads remain.
  No functions or initialized bytes are added; other terrain array bounds remain
  separate.

- Pack lifetime and primitive submission: the detach sentinel is distinct from
  null/free, and header/reserve constants expose the existing pack format and
  unsigned capacity gate. Seven drawing wrappers distinguish the game blend bit
  from quad booleans, preserving caller mutation, prefix copies, page ordering
  and work-pointer advances. World-line projection keeps its repeated origin,
  short delta and endpoint-only gate. Twenty-one instances retain 6,008 bytes;
  campaign/rain interface naming brings the affected scope to 24 instances and
  8,796 bytes. No functions or storage are added. Ripple/object-part macros remain
  explicit: typed extraction fails, while body duplication adds no clarity.

- Trial edit-list row preparation: a shared helper handles the highlighted title
  and ordinary preset rows. Completion controls the ordinary-row marker, while
  highlighting selects white text without a marker. Keeping the existing color
  expressions and live title lookup retains all 5,072 bytes and the 128-byte
  frame. This resolves the artificial selected-title branch as a readable
  matching reconstruction, without claiming the exact original helper spelling.
  No function or storage coverage is added. The progress-save and trial radar
  source-form debts remain open.

- Combat and terrain macro inputs: twelve paired weapon-swap checks are ordinary
  if statements, exposing their hold/release selector and the special attack's
  following gunfire branch. Shade sampling now names every input explicitly;
  the typed sampler changes instructions and is rejected. GAME/TRIAL attack and
  TRIAL terrain shading retain 12,588 text bytes and 184 jump-table bytes. Frame
  combinations, combo fallthrough, RNG order and partial/unbounded shade writes
  remain. No function or storage coverage is added.

- Visible-actor storage: GAME/TRIAL now define forty-pointer render rosters,
  adding 320 external BSS bytes in one shared C source. Repeated T2 intervals,
  indexed publication/consumption and T1's verified forty-entry roster support
  the allocation inference. Appends remain unchecked. The separate live-actor
  registry and 36-entry activation partitions do not gain a new declared bound.
  No functions or initialized file bytes are added.

- Map visibility and collision construction: projected-point checks expose all
  caller returns and share a typed projection helper plus a pure predicate. Three
  separate checks retain the original limit reloads. TRIAL node bounds are typed;
  coverage, pointer advance and count updates are explicit at each layer. Three
  functions retain 9,488 text bytes. Scratch writes, ignored GTE flags/depth,
  coordinate wrapping and collision-layer quirks remain. No new functions or
  storage are credited.

- Drawing/helper inputs: GAME/TRIAL screen-blend packets and invisibility's
  relative corners use ordinary typed helpers. Caller-owned joint-position
  temporaries retain the original copies; live owner reads, removal fallthrough,
  packet order and work-pointer publication remain. Object filename selection
  keeps a macro with explicit map/path inputs because a helper changes branch
  address placement. Four instances retain 7,696 text bytes without new function
  or storage credit.

- Water layers and fire breath: explicit effect allocation plus a typed water
  configuration helper replaces one capturing macro; three direct fire-blast
  emissions replace the other. The shared unwritten vector word, live yaw reads,
  burst timing, separate equal map cases and weather fallthrough remain. Three
  functions retain 1,568 text bytes and the 80-byte switch table. Inlining the
  factory or fire emission changes instructions and is rejected. No new function
  or storage coverage is claimed.

- Trial object definitions: action, variant and detail fields now connect setup,
  collision terrain, patrol eligibility and rendering. The four flame variants
  describe their verified height/scale/lighting behavior; container ID 13 names
  the shared no-loot breakable handler. The formerly unnamed editor height byte
  is tied to cursor placement and palette scaling. Thirteen functions retain
  20,972 text bytes and 132 jump-table bytes. The estimator's full-word check,
  emitter's pre-sentinel definition read, action cap priority and unwritten masks
  for unknown footprint kinds remain. This adds no functions or storage.

- Effect classification and dispatch: `Effect.kind` replaces the misleading
  `priority` name. The thirteen constructor categories and fifteen handler-table
  indices now have names. Pool reclamation skips kinds below POINT in insertion
  order; texture scrolling changes its handler after initialization while keeping
  its kind. GAME/TRIAL constructors, dispatch data, pool operations and texture
  cleanup retain exact bytes. This reviews the classification/interface portion
  of the effect system, not every particle or weather renderer.
- Trial mission settings: the signed halfword at mission offset `0x274` and
  settings offset `0x74` is named `format_version`. Both reset functions and all
  32 shipped missions use version 3; the menu resets placements for older values
  without rewriting the field. Page 12 is the settings-cancellation transition,
  established by its producer, dispatcher and editor caller. The dispatcher and
  page initializer now use the existing named page IDs consistently. This covers
  the settings interface and transition identities, not the entire trial editor.
- Actor identities and stealth contacts: 21 named actor IDs connect the resident
  GAME/TRIAL catalogs to creation, physics, combat, water, item and trial patrol
  special cases. The animal nibble remains distinct from the ninja dog and tiger.
  Stealth eligibility/interruption names the water, blocker, terrain and airborne
  bits; falling attackers keep their airborne exception. The alert-bit test still
  accepts both combat and search awareness. This reviews these identities and
  predicates, not every actor controller or the remaining actor catalog IDs.

- Trial actor data: the twelve-map, three-character voice lookup, attack-table
  path and two retained input-state slots now have source owners. The eight-byte
  loot terminator is identified by its layout and position beside the actor and
  voice tables; no trial reader is known. Unknown input-state identities remain
  explicit. These four owners add 1,202 exact initialized bytes, not functions.
  The two nonzero bytes after the local alert-duration initializer are alignment
  contents: the function copies only three halfwords to its local stack array.

- Story model resources: 106 character and 188 object entries retain their index
  order, original spelling and shared strings. The thirteen costume substitutions,
  sprite identities, shadow-joint exceptions and texture-slot boundary now use
  named catalog IDs. The strict model-290 remap exclusion remains unchanged.
  Five data-only sources recover 3,946 bytes of these catalogs, paths, monochrome
  caption colors, audio defaults and fade durations. The custom font bitmaps
  remain disc assets. Zero-filled story workspaces still need source ownership;
  this does not certify the entire cutscene subsystem.

- Trial command labels: the six retained indices match the drawing menu's 0/1
  tool-dependent first label and 2..6 tail. Only the first entry is accessed;
  the other five values remain unused. Their array identity is inferred from this
  correspondence. The unchecked direction-table spill into the first entry is
  preserved. This closes the ten-byte nonzero data gap without adding a reader.

- Shared engine paths: allocator/file-error messages, volume/loading paths and
  debug-menu formats now have source ownership in all five executables. Sound
  bank paths preserve the distinct GAME/TRIAL directories and shared MENU/SAVE
  menu bank. Nine data units add 865 matching bytes. Other primary-image data
  gaps still contain game constants/state as well as excluded library data.

- Shared actor tables: trial's 153 weapon records and 98 model-name objects
  agree with GAME after pointer relocation, as do its command/dispatch tables
  and Hermite basis. They now share the reviewed C definitions. Actor texture
  placements retain their opposite orders and distinct reference rows. Typed
  spawn origins, identity matrices and trial's six-slot item-marker registry
  complete this 7,270-byte ownership increment; rice and resurrection still
  inspect five marker slots while reset clears all six.

- Actor debug/status interfaces: route action labels, error-menu entries and the
  four thinking-nibble label arrays now own 373 exact bytes. Empty entries share
  the same string and array indices remain unchecked. The UI's historical names
  do not establish new AI function identities. Item pickup, resurrection and
  status recovery now share a named mask for poison, burning, confusion and sleep;
  colored-rice state/contact predicates preserve their original redundant checks.

- Standalone resource selection: boot/logo movies, title/options resources,
  menu motion and save executable handoffs now have authored path definitions.
  The five executable-specific overlay destinations share a single pointer
  definition with linker-supplied addresses. Eleven units own 548 exact bytes;
  SAVE retains its unused module destination. Referenced resource assets stay
  on the original disc.

- Shared engine state: file loading starts idle, with empty pack/cache counters;
  controller port/actuator defaults and the identity button mapping agree across
  all five executables. TRIAL's four control presets reuse the GAME definitions.
  Audio constants distinguish absolute voices 4..23 in GAME/TRIAL from the
  standalone index advanced modulo 20 before adding four. Ambient playback keeps
  its temporary voices 0..3 and restores the previous effect voice. Initialized
  allocator/cleanup state, background colors and three debug-menu history caches
  also have source owners. These 41 units add 1,214 matching bytes. Boot's debug
  history and the pad workspaces lie beyond their file payloads; the following
  increment resolves those specific storage owners.

- External workspaces: four PadPort records in each executable retain the two
  normalized ports and two input packets populated by PadInitDirect. ResetPadPorts
  clears their complete 152-byte extent. Boot's eight selections and eight title
  keys occupy another 96 bytes. These seven owners define 856 bytes of storage
  within the original startup clear ranges and beyond the file payloads. They
  link as BSS/COMMON without adding file bytes or matching-function credit.
  Other external game workspaces still need ownership and boundary review.

- File-cache and rendering storage: eight cached sectors, their sector/LRU
  indices and the two lookup records now have typed definitions in every image.
  File reads retain the extra sector even for exact sector multiples. Rendering
  uses named 80 KiB buffer sizes and preserves the 16-tag gap between two active
  2,048-tag lists. Camera/image descriptors and the three 1,024-entry projected
  vertex arrays also have owners; adjacent unexplained storage and unchecked
  indices remain intact. These 53 units own 1,008,876 BSS bytes across images,
  without adding function or initialized-data coverage.

- Model rendering: seven named modes expose the object/world color-bank split,
  terrain subdivision/blending, sky and software-backdrop paths, and editor
  wireframes. Object checks and per-vertex clip flags are distinct; the actor
  weapon path skips both. The unmasked sky/backdrop comparisons, unchecked
  dispatcher indices, signed mode storage and original rejection behavior stay
  intact. Renderer defaults, all three saved-color arrays and MENU's mutable
  color initializer now have owners: 2,108 file bytes and 6,144 BSS bytes across
  seven units. This reviews the renderer interface and these storage objects,
  not every rendering caller or all remaining model-related state.

- Motion playback and actor state: root/part masks and negative loop states now
  have names shared by animation, physics, death, wall, grapple and item code.
  Bit zero controls root translation and joint zero; bit 31 only controls active
  pose X/Z clearing. Negative blend frames, signed loop counters, pose-skip time
  advancement, the static-pose handoff, overlay's omitted final rotation control
  and spline interval truncation stay explicit. GAME/TRIAL/MENU loader state,
  GAME/TRIAL filename prefixes, TRIAL paths and MENU's identical Hermite basis
  now have owners. Model depth/color pointers and shared query vectors complete
  this 441-file-byte / 48-BSS-byte increment. This reviews the motion engine and
  these actor-state interfaces, not every controller or animation resource.

- Effect/item pools and resource slots: the free-pointer stacks initialize all
  64/32 entries but reclaim at 62/30. Effects remove the first eligible kind;
  items remove the first active entry after disabling its model-part collision.
  Their recursive retries and unchecked assumptions remain intact. Item clearing
  still preserves the final floor-height/trail fields. The four notifications
  keep their 60-tick duration, blink bit and front-only expiration rule. Named
  model, trial-objective and actor-texture counts describe distinct resources.
  Pool state, free stacks, typed sentinels and resource arrays now own 112 file
  bytes and 1,980 BSS bytes across 23 units. Sentinel sizes remain an inference
  from the existing types and pool layouts; the following eight/twelve bytes
  are not absorbed. This reviews allocation/resource interfaces, not every item
  controller, effect renderer or actor resource field.

- Collision lifecycle and query storage: the 64-entry capacity now connects
  allocation, terrain initialization and the eight-byte contact bitset. Deferred
  removal still repairs the moved part's index while leaving the vacated tail;
  disabled entries retain old contacts. Direct queries retain their full-capacity
  bound and signed-halfword distance truncation. The nearby search keeps its
  64-tick phase, strict per-axis range and cached index between scans. Paired
  impact feedback retains collision-index ordering, including flame emitters.
  Both collision tables, five probe/vector objects per image and the complete
  sixteen-cell trial map now have typed storage. Terrain/query defaults and the
  overflow message also gain owners: 132 file bytes and 6,576 BSS bytes across
  21 units. This reviews these engine interfaces and storage, not every collision
  consumer, low-six-bit attack identity or terrain builder.

- Gameplay camera: the action tables establish backward/turn/forward modes,
  correcting the former ready/climb names. Pose endpoint roles, water-hide row,
  snap/death states, aim limits and smoothing parameters now have names. The
  full-distance/narrowed-direction split, zero-distance retained speed, signed
  history rounding, overlapping initialization stores and retained snap requests
  remain explicit. GAME/TRIAL death/reverse/freeze differences and stealth RNG
  ordering are unchanged. Six three-sample history arrays gain 72 BSS bytes;
  the four bytes after each remain unowned. This reviews the shared gameplay
  camera and its state interfaces, not the story or map-editor camera handlers.
  Unaccessed stack storage remains documented without inventing its old types.

- Actor perception and layout storage: signed radar distances and HUD outcomes
  now have separate names, used by input, wall entry, mission music and both
  HUDs. Standing/crouching sight rows keep their original shared mutation and
  cached recognition/forget ranges. The 40 placements, 20 routes and eight route
  points use bounds established by original copies and traversals; route zero
  stays reserved and imported counts remain unchecked. Current-actor context,
  action requests, campaign input defaults, alert position, placements, routes
  and sight ranges gain ten owners: 116 file bytes and 3,640 BSS bytes. This
  reviews those interfaces and storage, not every AI program. Trial's discarded
  radar read remains a source-form debt below.

- Actor activation: the 30-tick packet budget, active/suspended partitions and
  trial's corpse/sparse policies now have names. Short quotas, unchanged active
  counts after suspension, vertical rejection and offscreen/home behavior remain
  intact. The 36-pointer local group stride does not establish either global
  actor-array capacity. The trial texture cursor also identifies GAME's retained
  reset slot; campaign still allocates textures with its separate ascending local
  index. Registry/visibility/control defaults and pack names gain 68 file bytes
  in seven units. A standalone halfword owner now covers each visible count;
  adjacent string bytes and padding are left untouched. This reviews activation
  and these resource/state interfaces, not all controllers or actor-array bounds.

- Ledge/grapple/concealment interfaces: ledge results distinguish valid grips
  from trial terrain-effect reports, which trigger the faster recheck. Grapple
  status is separate from its flight-speed field and shared countdown. Launch
  keeps its in-place X/Z rotation, attachment keeps its postdecrement delay, and
  rope drawing keeps its hand-depth blue channel and write-before-cap behavior.
  The normal controller stops the trail at 63; the 64-record backing array does
  not gain an extra safety slot. Concealment names casting, invisible and
  resurrecting states while preserving ordered sight tests and exact input
  gating. Seventeen definitions own 40 file bytes and 1,232 BSS bytes, including
  trace/aim/pull vectors and resurrection position. Other item controllers and
  the unidentified terrain transition categories remain separately reviewable.

- Inventory and mission HUD: the 21 inventory kinds, separate selector icon,
  five visible positions and high-bit invalid marker now have explicit names.
  Count/search/consume/refund retain their unchecked indexing, grapple exception
  and byte wrapping. Radar icon identities, five health slots and their lifetimes
  connect initialization and drawing. Repeated requests still do not refresh an
  existing timer; campaign's high-kind permanent bars remain distinct from trial.
  HudDigit now names its shared effect-loader/map-editor workspace consistently.
  Forty-one owners add 661 file bytes and 2,896 BSS bytes for item/HUD storage,
  trial overlays, scalar state and resource paths. Sprite padding, the four bytes
  after each 28-byte item image, and the paths' trailing alignment stay separate.
  Trial clocks/notices/prompts retain their signed arithmetic, decrement order
  and retained sprite fields. This reviews inventory and mission HUD code;
  remaining item controllers and standalone/editor UI are separate work.

- Combat AI: blade/unarmed/heavy chase and engagement phases, their ten-frame
  decision cadence, attack-item choice bits and the ranged category now have
  names. Home guarding and flanking use separate behavior states; ranged phase
  is a caltrop-request latch. Six-way dispatch remains separate from the five-
  column approach ranges, and the signed shifts/masked categories are unchanged.
  Byte-counter wrapping, the later saturating increment, RNG ordering, held
  attack suppression and diagnostic decision codes retain their original roles.
  GAME's difficulty-minus-one item lookup reaches ActorCombatPhase at difficulty
  zero; this adjacent read is preserved, without assuming normal menu reachability.
  Trial's empty item, approach, home, flank and confusion callbacks remain empty.
  This reviews these combat controllers and interfaces, not the unresolved trial
  radar source form
  or every actor behavior.

- Map cache and streaming: the 128 model slots, 1,360 pages and fixed arena
  partitions now share named sizes. Cell tags distinguish absent files, pending
  residency and the two allocation failures; the failures remain retryable.
  Exact page multiples still reserve an extra page, and compaction still leaves
  its trailing gap for a later retry. Pending-cell and audio phases keep their
  original reset, fade and delay ordering. Four definitions add 128 file bytes
  and 2,784 BSS bytes for shared state/defaults, the path buffer and page-owner
  array. The arena's trailing 0x400 bytes stay separate from reload scratch
  clearing. The view matrix uses its existing SDK name GsWSMATRIX, without
  claiming it as game-owned storage. This reviews cache/streaming interfaces;
  other map objects, terrain, story flow and rendering remain separate work.

- Map objects: static effects, dynamic roles and terrain actions use separate
  IDs. Doors remain visible after losing interaction; model removal is a
  separate sentinel. Blast contacts retain their prop-breaking and explosive
  chain reactions. Timer-before-culling order, attacker/remnant union lifetime,
  alarm subset tests, the explosive contact's object-index exclusion and trial's
  unsupported-kind collision dimensions remain unchanged. Trial still omits
  campaign container drops and uses its own flame/collision rules. Fourteen
  owners add 74 initialized bytes and 592 BSS bytes for state/defaults, fragment
  bounds, shared flame contacts and campaign sprites. The fourth primary sprite
  remains initialized but unselected; fading and pulse sprites now have role
  names. Loading, drawing, contacts, actions, remnants and cleanup are reviewed;
  the trial object-model table is now owned above; broader terrain/editor
  catalog and other source-table capacities remain separate.

- Mission sound and XA: sixteen programs and their tone field now have named
  encoding constants. Signed panning, retrigger filtering and advancement after
  failed key-on remain intact. Ambience retains the shared voice cursor, ordered
  random draws and variant-only default-note reset. Stop/resume and affected
  mission/streaming gates use the existing XA states consistently; resume seeks
  from the saved read position. Eleven owners add 110 initialized bytes and
  128 BSS bytes for shared state, program timers, ambience and trial's twelve
  theme-track entries. Packed BCD arithmetic, retries and the CD reply overread
  remain unchanged. The later XA workspace increment below resolves the full
  decoded-buffer allocation using the API type and all three repeated layouts.
  This reviews the game sound/XA wrappers and affected music interfaces, not
  broader mission flow, standalone audio or SDK implementations.

- Campaign and mission lifecycle: dispatch uses the established phase names;
  carried armor, poison and drawn-weapon flags agree across equipment selection,
  mission entry/exit, actor damage and story model selection. Target fallback to
  the player, duplicate-kind replacement, negative-health objective handling,
  unseen reach fallthrough, first uninitialized input/history and reset-time use
  remain intact. Preparation keeps its backward scan and partial carry reset;
  results keep signed narrowing, unchecked next-record access, special sequence
  rules and reward RNG order. Seventeen owners add 125 file bytes and 12 BSS bytes
  for sequence/map/player state, story accumulators, loading, model names, result
  formats/number sprite, previous area and the three mission targets. Unexplained
  neighbors and equipment bit 0x80 retain their unresolved status. This reviews
  the main campaign/mission/preparation/results/failure controllers and their
  interfaces, not the internals of every actor, renderer or loaded overlay.

- Terrain queries and coverage: the node's signed 4-by-4 mask replaces the
  ambiguous division field. Flat holes stop the height search; masked-rectangle
  holes allow later nodes. The wall-rebound option names its two corner-filter
  exceptions. Cache retention on early misses, signed coordinate/shift behavior,
  partial water tests and ray count/retreat differences stay explicit. Trial
  footprint consumers retain their partial shape-bit tests and narrowing, and
  collision publication still uses allocated capacity rather than emitted count.
  The persistent allocation is now named TrialCollisionNodes. Three owners add
  eight initialized bytes for its pointer and both terrain-effect gates. This
  reviews common queries and the coverage/construction interface, not all trial
  terrain rendering, catalog entries or actor controllers.

- Trial terrain rendering and resources: generated chunks, corner lighting,
  slope levels and local face metadata have distinct names. The editor stores a
  group index separately from the source terrain model ID. Vertex sharing keeps
  left-then-above replacement, marker/index reuse and three-vertex rounding;
  face merging retains unchecked relative indices and asymmetric occupancy
  writes. Lighting preserves shared-corner overwrite/RNG order and untouched
  channels; visibility visits all sixteen slots, and drawing remains row-major.
  Theme-only teardown retains chunks/collision nodes. Nine owners add 28 file
  bytes and 96 BSS bytes for counters, pointers, limits, the header template and
  generated chunks. Twelve shipped themes confirm differing model/group counts:
  the variant search's original model-count bound can reach neighboring state
  on a miss and is retained. Source array/resource-path capacities remain open.
  This covers the terrain rendering/resource path and group-index consumers;
  it does not complete the broader editor, catalog or controller review.

- Trial map editor: all 42 currently owned functions have a recorded source
  review spanning lifecycle/menus, controls/camera, placement rules, patrols and
  scene/palette/HUD rendering. Group/action names come from the twelve shipped
  themes and T2 consumers; special placement names come from the resident
  catalog. Exact input tests, edit-before-movement ordering, unchecked deletion
  and catalog lookups, directed slope links, packed patrol behavior, stale fields
  and draw/packet order are preserved. Twenty-four owners add 738 initialized
  bytes and 32 BSS bytes. The path and face buffers, partial/write-only records
  and unexplained neighboring storage remain open. This closes the function
  read-through for this module, not its remaining data-ownership work or the
  broader trial resident/menu scope.

- Trial menu overlay: all 27 owned functions have a recorded source review of
  previews, list/briefing/results pages, records, unlock codes and card transfers.
  Working/preset/card list identities, negative count states, four-row paging,
  copy destinations and preset-set bounds now have names. Stale count snapshots,
  forced-character restoration, record RNG/checksum order, duplicate request
  publication, unchecked accesses and original card handoffs remain intact.
  Nineteen owners add 42 file bytes and 428 BSS bytes for results input, resident
  selection/card state, three preview resources and both retained settings
  records. This read-through left two source-form debts; the edit-list is now
  resolved above, while progress-save remains open. Resident
  paths/card caches and other menu storage remain outside this increment.

- Resident trial menus: fifty menu, session and mission-file functions have
  recorded source reviews. Keyboard geometry/layout, one-based character
  restrictions, repeat inputs and save-list identities now have names. The
  missing-card write and confirmation choice share address `80083f3a`; removing
  the misleading CardWasMissing alias exposes the original reset to No. Stale
  list accesses, whole-workspace name deletion, unchecked font/text operations,
  format-failure acknowledgement returning ACCEPT and title/record edge behavior
  remain intact. Twenty-four owners add 666 file bytes and 1,092 BSS bytes for
  retained state, paths/text constants, name/sprite workspaces and card filenames.
  The image descriptor capacity stays unresolved: the shipped archive has 65
  entries, while only sprite teardown establishes a 68-slot bound. Shared glyph
  and raster helpers, other trial controllers and remaining storage are separate.

- Standalone menu flow and shared drawing: thirty-three MENU functions cover
  title/movies, mission/prologue selection, options/records and the font/raster
  helpers. Eighteen SAVE and twelve TRIAL instances reuse the reviewed helpers.
  Title/volume choices, character indices, four visible record rows, eleven
  mission slots and full-VRAM clearing now have names. Exact input words,
  asymmetric horizontal navigation, volume rounding, uninitialized input/history,
  null-text initialization fallthrough, signed narrowing and unchecked parsing
  stay explicit. Thirty-five owners across nineteen new source files add 126
  file bytes and 1,024 BSS bytes for retained state, complete sprite slices,
  the glyph buffer, sprite caches, font regions and record-number quad. The
  unsupported 256-entry stage-array declarations are now unsized. Stage/image
  capacities and the default font sprite allocation remain open; card/save/boot
  controllers are reviewed below. Bitmap assets and SDK implementations stay
  excluded.

- Card/save/boot controllers: thirty-eight function instances cover the game
  card service/dialogs, standalone save and executable handoff, boot flow and
  shared save initialization/checksum. Polling states, two-port/card limits
  and initial inventory identities now have names. Trial list transitions and
  the card poller use the same skip-next-scan word; its misleading separate
  TransitionStarted alias is removed. Rising-bit dialog input, exact-word boot
  skipping, old-state missing guards, retained choices, postincrement waits,
  callback/request order, incomplete checksum coverage and unused save-block
  tails remain unchanged. Thirty-two new owners add 305 file bytes and 3,600
  BSS bytes for directories, request/counter state and independent dialogs.
  The existing trial skip owner is renamed, not counted again. Filename-buffer
  capacity remains unresolved; card icons remain assets and the SDK stays opaque.

- Effects, texture animation and weather: ninety-four GAME/TRIAL function
  instances cover lifecycle/resource initialization, scrolling and frame copies,
  map effects, rain/snow/thunder, generic point/rectangle/sprite/quad drawing,
  transforms and smoke/explosion constructors. Named archive slots and weather
  counts expose the existing roles. Density advances only a counter while the
  storage pointer walks consecutive blocks; snow keeps the existing after-weather
  callback. Rain publishes its mode as the thunder setting, then resets it to
  base density; preserving this reuse and shifted bounds retains both originals.
  Timer wrapping, partial initialization, projection/scaling and RNG/packet order
  remain unchanged. Eighty new owners in forty sources add 64 file bytes and
  2,952 BSS bytes for retained state and complete resource descriptors. The sixth
  ExplosionSprites entry is the same storage as SmokePuffSprite; only the first
  five entries animate explosions. Specialized particle/blood/fragment/trail and
  other item controllers remain separate reviews. Pool/interface coverage overlaps
  earlier increments, so these counts are not an additive humanisation total.

- Specialized effects and screen blending: 117 GAME/TRIAL instances cover
  blood/drops/pools/ripples, trails, fragments, sprite callbacks/emitters,
  paper/wind/ambient particles and screen effects. Appearance and restorative
  modes now have names at actor/item/story callers. The 16-slot weapon ring
  retains its count limit of 15; the 48-slot line trail still writes its last
  slot without drawing it. Fragment construction retains six RNG samples written
  into the same UV field. Blood burst phase, fixed fragment count, 8-by-8 screen
  grid, pattern identities and corner delays now have explicit roles. Six new
  owners add 24 file bytes and 1,280 BSS bytes. TRIAL's smoke callback and healing
  entry stay empty; the callback also bypasses generic sprite aging. Original
  unknown fields, unchecked slopes/depths, partial writes, RNG/packet ordering
  and story-sprite scale truncation remain. The original single-iteration fuse
  loop stays: straight-line setup loses 52 bytes. Complete item/story controllers
  and wider storage remain separate work.

- Item controllers: 127 GAME/TRIAL instances cover shared initialization,
  update/motion, projectiles, explosives, status clouds, rice/pickups, medicine,
  invisibility, teleport and resurrection. Established collision kinds, item
  archive slots, motion results, grenade phases and explosion modes have names.
  Model identity remains distinct from collision identity: both spears keep
  arrow hit kinds. Scaled motion preserves clearing speed before its Y rollback
  and using X velocity for the splash's Z offset. Fire arrows keep their shared
  water/detonation bit, with blast ticks taking priority on the next update.
  Post-removal continuation, stale markers/caches, unchecked terrain results,
  RNG and all GAME/TRIAL differences remain explicit. One GAME data owner adds
  eight initialized bytes for the resurrection timers. Unknown contact kinds
  remain numeric. Prior pool/HUD reviews overlap this scope; changed actor-damage,
  map-contact and story callers receive interface naming only.

- Story and movie playback: all 39 event functions, 33 movie-module instances
  and the resident GAME movie sequence have individual reviews. Named frame,
  interpolation, face-animation, screen-state and portrait-age constants retain
  narrowed arithmetic and the original update order. Position tracks remain
  displacement keys; rotations remain absolute. The eight-picture scan still
  overlaps the caption offset. Freed-resource reads, one-frame-ahead expressions,
  unbounded script indices, zero-direction final blood emission and distinct
  drawn/catch-up paths remain. Seven portraits draw while eight state bytes are
  cleared. Forty-eight owners add 3,800 game-state bytes and 208,896 bytes of
  storage for the preserved Sony VLC routines, not recovered library code. T1
  supports the movie poll-counter idiom; its different buffer/layout/first-slice
  behavior is not imported. Opening waits retain their longer limit. Remaining
  animation-pointer/portrait storage and unclassified neighbors stay explicit.

- Model/motion helpers and handwritten rendering: 109 C instances in 29 sources
  cover model allocation, coordinates, projection, color state, motion setup and
  playback, splines and scalar geometry. TRIAL now shares the identical manager
  source. Twenty handwritten instances in six assembly sources have separate
  reviews. Relocation and parent sentinels, scratchpad selection, object bounds,
  clipping, fog, subdivision and blend constants now have names. Batch lookahead,
  software's extra-vertex iteration, signed ordering counts, unchecked indices,
  narrowed arithmetic, DMA order and overlay's omitted final joint restore remain
  intact. The empty SAVE compactor remains C. No storage ownership is added;
  changed item/map callers receive interface naming only.

- Shared frame/file/input helpers: 91 C instances in fourteen sources cover
  presentation, buffer switching, graphics initialization, cleanup and executable
  handoff, file lookup/loading, input sampling/history and vector differences.
  Frame budgets now have names. Boot keeps its different negative-interval time
  behavior; exhausted packet buffers, retries, path mutation, callback resets,
  cleanup RNG and history aging retain their original ordering. Forty-nine owners
  add 230 file-backed zero bytes and 48 BSS bytes for scalar engine state and
  three query vectors. Directory and cleanup-table capacities remain unresolved.
  This overlaps earlier interface and vector reviews.

- Actor movement and water: 46 C instances in 28 sources cover action/velocity
  helpers, update/drawing dispatch, physics, normal/ready/crouch movement,
  jumping/falling, floor alignment, water/swimming, recovery, splashes and
  transitions. Named physics flags retain the unknown cleared bit 23. Water
  states, depth thresholds, splash modes, breath capacity and travel effort now
  have explicit identities. Signed depth narrowing, gravity overshoot, separate
  wall escape steps, TRIAL's retained dive escape vector, offscreen pose updates,
  jump fallback and partial landing-velocity reset remain. No storage is added.
  Changed constructor/HUD/medicine/damage callers receive interface names only;
  damage, hurt/death and other behavior/resource controllers remain separate.

- Actor combat and damage: 28 C instances in nineteen sources cover status/hit
  damage, hurt/death, stealth setup, attack playback, equipment/contacts, body
  collision, defeat attribution and alert duration. Hit immunity, fatal-hit
  markers, ordinary death variants, pain cues, combo and clash timing have names.
  Body collision setup uses a local vector pointer. Poison recovery still
  hurts on that tick; hurt damping can cross zero; death preserves unused RNG;
  stealth retains exact-frame events and interruption behavior. GAME/TRIAL ray,
  projectile, music, blood and item-drop differences remain. No storage is added.
  Constructor/catalog/physics edits are interface naming only.

- Actor resources and placement lifecycle: 34 C instances in 29 sources cover
  creation, model/texture loading, actor/aim lookup, placements, patrols, layouts,
  labels and mission actor setup. Constructors now share source with the original
  variant branches. Voice-bank selection, texture placement, weapon-model count
  and layout offsets have names. Position reads before reset, freed model-header
  access, negative texture-slot relocation and placement removal's stale tail
  read remain intact. Four TRIAL resource paths gain a 71-byte owner; their
  following alignment byte and unresolved global capacities stay separate.

- Wall/ledge/carry and grapple controllers: 26 C instances in eleven sources
  receive complete read-throughs. Wall transition/slide/exit values, ledge
  reach/tolerance and recheck/drop timing, and body-drag reach now have names.
  Shared clip mutation, corner rollback, item refund ordering, failed-shimmy
  overwrite and nearest-actor rejection remain. GAME/TRIAL ledge and aim-trace
  variants stay separate; grapple rotation, attachment countdown, rope color
  and write-before-cap behavior remain intact. No storage is added. Earlier
  ledge/grapple and terrain interface reviews overlap this scope.

- Actor input and idle/patrol behavior: 26 C instances in seventeen sources
  cover the two input dispatchers, command/item/chase/patrol input and eight
  idle/awareness callbacks. Wander phases, route turns, probe/timing constants
  and suspicion/lost-target cues have names. Early-return flag behavior, TRIAL's
  copied-actor target probe, GAME tick versus TRIAL animation-loop waits, byte
  counter wrapping, forced-input narrowing and RNG ordering remain intact.
  No storage is added. The trial radar self-assignment is still explicitly
  unresolved; this read-through does not certify that source form as humanised.

- Actor search and perception: 29 C instances in nineteen sources cover
  pursuit/wait, corpse response/notice, bait setup/control/restoration, fleeing,
  confusion, sight/surroundings, distance/radar/alert and movement/combo input.
  Pursuit/confusion states, sight cadence/cones/ray steps and search timing now
  have names. Signed flag/cursor narrowing, corpse timeout without phase advance,
  borrowed bait pointers, per-call geometry versus staggered visibility and
  TRIAL-specific retargeting remain. Cue 9's broader SEARCH name accounts for
  both lost-target and corpse-search use. No storage is added; the input
  dispatchers receive only that interface refinement in this pass.

- Actor item use and feedback: 35 C instances in seventeen sources cover item
  entry/playback, positional audio, rumble, flame fan/burn sprites, foot shadows,
  thinking registration, notice/range/pad helpers and the two empty entries.
  Frame/aim/release limits, sound roles, rumble scales and effect/shadow constants
  have names. Consume-before-dispatch/refund, one-sided yaw, TRIAL support gaps,
  explicit-reference audio asymmetry, short narrowing and first-corner shadow
  clipping retain their original behavior. Empty entries keep explicit unknown
  identities. No storage is added; other changed callers receive sound-cue
  interface names only.

- TRIAL mission and death-music paths: eleven new string owners add 325 net
  initialized bytes. The existing four actor paths and menu executable path
  remain at their addresses alongside separate physics/damage music strings
  and mission module/music/pack/weapon/pause/quit/narration/loading paths.
  All sixteen source definitions have verified linked addresses; final alignment
  gaps are separate. This adds one distinct C source and no functions or assets.
  This increment changes no track tables. The existing music owner and later
  narration recovery are recorded below; wider storage remains separate.

- Shared allocator/controller/image utilities: 120 C instances in seventeen
  sources cover allocation/reallocation/free/size/compaction, hashing, pointer
  bundles, controller lifecycle/read/reset/vibration, TIM loading, sprites,
  backgrounds, loading screen, debug menu and fatal-error wrappers. Named units,
  protocol fields, palette flags and menu/sprite constants preserve the original
  arithmetic, overlap, state fallthrough, sign/magnitude zeroes, STP conversion,
  free-before-sync and menu edge cases. No storage is added; all Sony routines
  remain preserved dependencies. Earlier engine/storage/menu interfaces overlap.

- TRIAL narration catalog: 83 tracks and a zero terminator gain a typed 672-byte
  owner. The terminator read in PlayXaTrack establishes the end; the following
  80 bytes are separate. Mission and briefing callers now name objective and
  completion cues, preserving map offsets, character selection, stealth/time
  variants and the invalid-objective uninitialized local. Trial menu loads use
  the existing 160-byte MissionMusicTracks definition instead of an untyped
  death-music alias. The two tables are distinct from GAME/MENU's introduction
  catalog. This adds one C data source and no functions or encoded audio assets;
  caller edits are interface naming, not new full-function review counts.

- TRIAL mission/map workspaces: the full 8 KiB editor mission and 1,024 decoded
  twelve-byte cells now have typed owners. The former 128-byte settings owner is
  replaced, adding 20,352 net BSS bytes. Header/settings/packed-map/placement
  aliases refer to their original member offsets; packed cells remain a flat
  view over the two-dimensional record member. Whole-record reset/copies and
  the map clear/traversal establish the boundaries. Unknown mission fields,
  unchecked placement coordinates and the sampled checksum remain unchanged.
  Two reset/decode callers use existing grid and empty-marker names. No new
  function review or initialized-data credit is claimed; neighboring dynamic
  model/group/definition arrays remain separate ownership work.

- TRIAL common menu labels: eleven pointer entries and their previously
  preserved strings gain a 128-byte owner. Named indices replace the partial
  no-limit, confirmation and stealth views while preserving unused editing
  labels, the repeated none string and the copy literal shared with the card
  messages. The objective catalog still shares the stealth caption. Contiguous
  pointers and compiler literal order support the catalog grouping without
  establishing the original declaration. Caller edits are interface naming;
  no additional function review or SDK recovery is claimed.

- Audio interfaces and playback: 57 C instances in eighteen sources cover bank
  lifecycle, effects/reverb/volume, ambience and XA control/signal sampling.
  Catalog parameters are typed; selectors, retrigger/pan constants, ambience
  gates and sample-window units have names. GAME/TRIAL's absolute voice cursor
  and standalone's advance-first index retain their distinct negative-ID,
  masking and failure behavior. Callback overread/retry quirks and RNG order
  remain. The three character bank prefixes gain six initialized bytes across
  GAME/TRIAL; following zero bytes and decoded-workspace capacity stay separate.
  Prior mission-audio/interface work overlaps this review.

- Standalone audio/record data: MENU/SAVE/boot reuse the matching bank/level
  definitions, and MENU reuses the XA playback/archive records. Their 46 bytes
  remain file-backed zero storage, with intervening gaps separate. Two inline
  record-screen formats naturally join the existing uncleared-time literal,
  adding seven data bytes while preserving all 1,992 text bytes and string
  pooling. Existing linker aliases refer into the source-owned literal block.
  No new source file, function review or SDK implementation is counted.

- Menu descriptor/font storage: three 36-byte default font sprites and the
  48/48/68-entry image tables gain 4,700 external BSS bytes. Descriptor counts
  follow the repeated layouts ending at the independently addressed sprite
  arrays and agree with their fixed teardown bounds. The full font object is
  an inference from its typed pointer and established sprite ABI; only RGB is
  consumed. Four trailing bytes per font object stay separate. Archive loads
  and lookups remain unchecked. This resolves those specific allocation reviews,
  adding three C sources without function or file-byte credit.

- Combat AI callbacks: twenty GAME/TRIAL instances in twelve sources cover
  dispatch, approach/home/flank tactics, item choice, the three melee styles,
  ranged combat and dog movement. Six catalog-backed adversary IDs, contact/
  wait/turn constants, recoil input, burning-target phases and ranged/dog
  thresholds have names. RNG order, byte wrapping versus saturation, short
  attack returns, input replacement and callback-specific branch markers remain.
  T2's unreachable zero-timer bark is preserved despite T1's different timer-30
  voice. Trial tactics/item choice stay empty. Earlier combat-interface work
  overlaps; no storage or additional matching-function credit is claimed.

- File-read name and retained menu records: five repeated 80-byte payload
  intervals gain one shared buffer definition. Capacity is inferred from the
  complete repeated layouts; the unchecked copy still happens before the busy
  check. A separate retained TRIAL notice layout agrees with live sprite-13
  positioning, and an unused default card title gains its own string owner.
  The keyboard's fourteen entries remain distinct. These add 461 file bytes
  and two sources, no functions; the intervening unidentified byte sequence and
  card artwork remain separate.

- Editor/story module storage: the twelve-byte preview cell and sixteen-byte
  cursor vector gain typed owners, preserving unidentified/write-only members
  and separate trailing intervals. The story animation table owns 32 pointers,
  supported by its complete interval and the parallel face arrays. Portrait
  storage expands to eight sprites to match its interval and eight state slots;
  drawing and aging retain their separate seven-slot limit. These inferences
  add 192 file bytes and three C sources, no new function credit or behavior.

- Campaign flow and scoring: ten GAME controller instances retain 14,972 text
  bytes while screen return codes are distinguished from mission outcomes.
  Pause phases/commands, reset and ending timers, score/reward policy and table
  dimensions have names. The first input/history, reset-time finish tick,
  objective fallthrough, signed score narrowing, cross-row record access and
  RNG/stock edge cases remain. This deepens the earlier lifecycle review and
  adds no storage; the event-module caller receives interface naming only.

- Mission equipment and training: all seven game/datamng.bin C functions retain
  8,968 text bytes. Equipment feedback, carry/stock/history limits and commands,
  training captions/guard-state checks, and arrow timing/aim lengths are named.
  The free-grapple refund, slot-loop sentinel, thirty-byte inventory/tail clear,
  inherited camera latch, short narrowing, live reads and RNG order remain.
  Two simpler outline-cursor forms fail the instruction comparison, so the
  existing promoted-row form is retained. No storage or new functions are added.

- TRIAL mission and HUD: fifteen functions in eleven sources retain 13,236 text
  bytes. Named event-history fields replace four stack indices, and direct typed
  save accesses remove the trivial accessor while preserving the complete
  mission body. Return modes distinguish retry from results, including failed
  runs with record insertion disabled. Timing/atlas constants and objective
  carrier slots are named. Event priority, multiple-event collapse, strict versus
  inclusive timeouts, inherited inputs/state and repeated notice draws remain.
  A row-multiplication candidate changes instructions; the original shift stays.

- Shared callback/directory storage: five sixteen-pointer callback arrays and
  five 256-record directory arrays now use two ordinary uninitialized C owners.
  Capacities are inferred from the repeated complete intervals ending at
  independently addressed neighbors; registration and archive copies remain
  unchecked. The 10,560-byte logical storage includes 5,112 original file-zero
  bytes and 5,448 bytes beyond the files. Explicit linker overlap ownership
  preserves the complete file tails without splitting the C arrays or adding
  initialized-byte/function credit. Other storage boundaries remain open.

- Map cache/streaming control flow: two statement macros are removed while
  retaining all 4,208 text bytes. Read requests use an ordinary inline helper
  with explicit returns at the two scan sites. Cache installation is visible
  in both search branches, including its shared short cursor and returns.
  A separate helper cursor changes allocation; direct matrix-array access also
  changes instructions. Both alternatives are rejected. Existing retry, copy,
  compaction, audio and cursor-underflow behavior stays unchanged. This deepens
  the earlier cache review without adding function or storage coverage.

- Menu text workspaces: the repeated 32-byte card filename buffers, paired
  256-entry stage-name/ID arrays, and TRIAL's 64-byte mission path and 32-byte
  full-width output gain typed owners. Capacities are inferred from complete
  repeated/parallel intervals. Unchecked copies, parser append/sentinel behavior,
  failed record-name lookup and conversion termination remain unchanged. Seven
  objects in six owners add 1,728 external BSS bytes and four C sources, with
  no new function or initialized-file-byte credit.

- XA signal workspace: the complete decoded-data object now has a typed owner
  in GAME/TRIAL/MENU, adding 12,288 external BSS bytes in one shared source.
  Its size agrees with the repeated LoadedImage boundary and the documented
  API type. The meter names its left-channel input while retaining all three
  156-byte bodies, unchecked half selection, sampling and saturation. The
  unconsumed storage gains no access, and no SDK implementation is added.

## Function review coverage

| Scope | Reviewed functions | Remaining work in this scope |
| --- | --- | --- |
| `trial/mapmake.bin` | All 42 owned C functions; 31,868 matching text bytes | Unidentified fields and unexplained zero storage; face/resource-path/preview/cursor owners are reviewed above, with original declaration bounds distinguished from inferred storage |
| `trial/menulay.bin` | All 27 owned C functions; 30,664 matching text bytes | Progress-save source form; tiny zero intervals. The edit-list form is resolved above. The 416-byte card icon remains an excluded asset. Resident menu storage is tracked separately. |
| Resident trial menu/session/mission-file code | 50 C functions in 29 source units; 23,700 matching text bytes | Card-settings/path/wide-text storage is reviewed above; the cache tails' role and original declarations remain unknown. Shared drawing helpers and other TRIAL functions are separate scopes. |
| Standalone menu flow and shared drawing/fonts | 33 MENU functions in 32 sources, plus 18 SAVE and 12 TRIAL instances; 28,792 matching text bytes | Stage-array and image/font storage is reviewed above; remaining state, card/save/boot controllers and other executable functions are separate scopes. |
| Card service/dialogs, standalone SAVE/boot flows, save initialization/checksum | 38 C instances in 20 distinct sources; 22,960 matching text bytes | Card filename storage is reviewed above; other executable functions remain separate. The trial checksum instance overlaps the earlier menulay review. |
| Effects/resources, texture and map effects, weather and generic particle drawing | 94 GAME/TRIAL C instances in 37 distinct sources; 32,052 matching text bytes | Other actor/item controllers, unidentified texture/weather fields and wider storage remain separate. Specialized handlers are reviewed below; pool/interface reviews overlap earlier increments. |
| Specialized blood/particles, trails/fragments, callbacks, paper/wind and screen effects | 117 GAME/TRIAL C instances in 56 distinct sources; 59,216 matching text bytes | Other item/story controllers, unidentified effect fields and wider storage remain separate. Changed callers receive interface naming only. |
| Item initialization/update/motion, projectiles, explosives, status effects, pickups and recovery | 127 GAME/TRIAL C instances in 68 distinct sources; 57,192 matching text bytes | Unknown contact kinds and wider ownership remain; prior pool/HUD reviews overlap. Actor-damage/map/story caller naming does not claim a full review of those controllers. |
| Event/story engine, three movie modules and resident GAME movie sequence | 73 C instances in 42 distinct sources; 30,096 matching text bytes | Other unexplained storage remains; animation pointers and eight portrait slots are now owned with the original seven-slot draw limit; glyph artwork and Sony implementations stay preserved. |
| Model/motion helpers, scalar geometry and handwritten rendering | 109 C instances in 29 distinct sources, 26,660 text bytes; separately, 20 handwritten instances in six sources, 24,900 bytes | Existing unidentified stack storage and broader data ownership remain explicit. Earlier motion/render interface reviews overlap; changed map/item callers are not additional complete reviews. |
| Shared presentation, graphics setup, cleanup/handoff, file lookup/loading, input history and vector difference | 91 C instances in 14 distinct sources; 25,656 matching text bytes | Directory/cleanup storage is now owned with the layout-inferred capacities above. Other input/resource helpers and broader ownership remain; earlier interface/vector reviews overlap. |
| Actor update/drawing, movement, physics, water/swimming and action transitions | 46 C instances in 28 distinct sources; 59,760 matching text bytes | Other actor controllers/resources and storage capacities remain separate; unknown cleared bit 23 and stack intervals stay explicit. Constructor/HUD/damage caller edits are interface naming only. |
| Actor hit/status damage, hurt/death, stealth/attacks, equipment/contacts and defeat | 28 C instances in 19 distinct sources; 46,488 matching text bytes | Remaining lifecycle/resources, ledge/wall code and wider storage stay separate. Unidentified hit kinds, actor IDs and stack storage remain explicit; prior interface reviews overlap. |
| Actor creation/resources, lookup, placement/patrol lifecycle and mission actor setup | 34 C instances in 29 distinct sources; 15,420 matching text bytes | Visible roster, registry and error-buffer storage is owned; original registry/message declaration bounds and unused stack types remain unknown. Other actor/engine controllers and storage are separate. Earlier activation/perception/mission reviews overlap. |
| Wall/ledge/body-drag control and grapple launch/status/flight/rope/aim trace | 26 C instances in 11 distinct sources; 22,756 matching text bytes | Other actor/item input and storage remain separate; unidentified terrain transitions and stack intervals stay explicit. Earlier grapple/ledge interface reviews overlap. |
| Actor input dispatch, command/item/chase/patrol input and idle/awareness callbacks | 26 C instances in 17 distinct sources; 23,412 matching text bytes | Trial radar source-form debt remains open. Search/bait/corpse behavior and broader engine/storage work are separate; prior AI/perception interfaces overlap. |
| Actor search/wait, corpse response/notice, bait, fleeing/confusion and perception/input helpers | 29 C instances in 19 distinct sources; 19,864 matching text bytes | Actor item-use/feedback helpers, broader engine review and data ownership remain separate. Earlier AI/perception interfaces overlap; the two input-dispatcher cue renames do not add full reviews. |
| Actor item entry/playback, positional audio, rumble, flame sprites, shadows and thinking/input helpers | 35 C instances in 17 distinct sources; 15,292 matching text bytes | Shared engine/resource/input reviews and data ownership remain separate. The empty entries have no proven semantic names; other changed callers receive cue naming only. Prior actor/item/effect interfaces overlap. |
| Shared allocator, file hash/pointer bundles, controller protocol, TIM/sprite/background and loading/debug helpers | 120 C instances in 17 distinct sources; 32,976 matching text bytes | Wider data ownership and two trial source forms remain. Sony calls stay external; earlier engine/storage/menu reviews overlap. |
| Audio initialization, bank loading, effect playback/volume/reverb, ambience and XA control/signal sampling | 57 C instances in 18 distinct sources; 10,056 matching text bytes | Decoded-sample storage is resolved above; wider ownership remains. Earlier mission-audio/state/interface reviews overlap; changed mission/story callers receive selector names only. |
| Combat dispatch, approach/home/flank tactics, combat item choice, blade/unarmed/heavy/ranged/dog callbacks | 20 GAME/TRIAL C instances in 12 sources; 25,844 text bytes | Two trial source-form debts and wider ownership remain separate; earlier combat-interface review overlaps. Catalog edits are identity naming only. |
| Campaign entry/dispatch, introduction/movie/event handoff, mission preparation/gameplay, results/failure and number drawing | 10 GAME C instances in 10 sources; 14,972 matching text bytes | Earlier lifecycle/movie/utility reviews overlap. Wider storage, two trial source forms and other gameplay controllers remain separate; event-module changes are interface names only. |
| Mission equipment/description, training and scenario/arrow spawning | All seven game/datamng.bin C functions; 8,968 matching text bytes | Existing T1-style outline-row promotion is retained; unknown saved tail fields, module padding and wider ownership remain. Actor catalogs/motion data are separate existing recovery. |
| Resident TRIAL mission/actor helpers, HUD, timer/notices/failure prompt and pause image | 15 C functions in 11 sources; 13,236 matching text bytes | Earlier actor/HUD/interface reviews overlap. Mission path storage is reviewed above; wider storage remains. Session/pickup changes are interface naming only. |
| File-pack loading, game primitive submission and world-line projection | 21 C instances in three sources; 6,008 matching text bytes | The pack loader's unaccessed stack interval remains unidentified. Earlier file/effect interface reviews overlap; rain/campaign changes name interface arguments only. |
| Map drawing, nearby marking, distance, visibility and screen tests | Six C instances in five sources; 8,960 matching text bytes | Earlier map-interface and screen-helper reviews overlap. Map loader/cache/storage caller edits name sentinels only; broader ownership remains separate. |

This table records completed read-throughs within the stated scopes. Other
reviewed increments above remain valid without claiming complete parent modules.
The per-function notes and source hashes are recorded in
`.build/trial-editor-humanisation-20261205/function-review.json`,
`.build/trial-menu-humanisation-20261205/function-review.json`,
`.build/trial-menu-resident-humanisation-20261205/function-review.json`,
`.build/standalone-menu-humanisation-20261205/function-review.json`,
`.build/card-save-boot-humanisation-20261205/function-review.json`,
`.build/effect-weather-humanisation-20261205/function-review.json`,
`.build/specialized-effects-humanisation-20261205/function-review.json`,
`.build/item-controller-humanisation-20261205/function-review.json`,
`.build/story-movie-humanisation-20261205/function-review.json`,
`.build/model-motion-render-humanisation-20261205/function-review.json`,
`.build/engine-state-humanisation-20261205/function-review.json`,
`.build/actor-movement-humanisation-20261205/function-review.json`,
`.build/actor-combat-humanisation-20261205/function-review.json`,
`.build/actor-resources-humanisation-20261205/function-review.json`,
`.build/actor-wall-ledge-humanisation-20261205/function-review.json`,
`.build/actor-input-humanisation-20261205/function-review.json`,
`.build/actor-search-humanisation-20261205/function-review.json`,
`.build/actor-item-feedback-humanisation-20261205/function-review.json`,
`.build/engine-utilities-humanisation-20261205/function-review.json`,
`.build/audio-interfaces-humanisation-20261205/function-review.json`,
`.build/actor-combat-ai-humanisation-20261206/function-review.json`,
`.build/campaign-flow-humanisation-20261206/function-review.json`,
`.build/mission-module-humanisation-20261206/function-review.json`,
`.build/trial-mission-hud-humanisation-20261206/function-review.json`,
`.build/trial-object-flags-humanisation-20261206/function-review.json`,
`.build/map-effect-helpers-20261206/function-review.json`,
`.build/object-draw-helpers-20261206/function-review.json` and
`.build/map-visibility-helpers-20261206/function-review.json`; source
and provenance remain tracked even though generated evidence is ignored.

## Opaque field decisions

These members have been reviewed against their recovered consumers. An opaque
name records missing original meaning; it is not a request to invent a name or
remove storage. Whole-object copies and checksum reads are distinguished from
code that interprets a value. The natural-alignment fields removed above are
separate from this table.

| Retained storage | Observed handling |
| --- | --- |
| `VolumeHeader.unknown04` | The directory/file loader skips this four-byte word; it is zero in the shipped volume header. |
| `TerrainMap.unknown00` | GAME leaves it unread; TRIAL publishes zero. Shipped MCD values vary. |
| `StoryScriptHeader.unknown04` | No playback reader; 142 EVT headers contain 21 values, from 0 to 3,300. |
| `StoryAnimation.unknown08` | Loading/spline updates do not consume or relocate it; all 1,017 inspected animation records contain zero. |
| `StoryMotion.unknown1dc` | Actor loading clears it; recovered motion/drawing consumers leave it alone. |
| `TextureAnimationEffect.unknown31` | Cleared with its effect slot; no animation-field consumer. |
| `TextureScrollEffect.unknown14/unknown15` | Map setup explicitly writes zero; scrolling callbacks do not read them. |
| `WeatherBlock.unknownD0[12]` | Rain/snow setup, reset and drawing do not access these bytes. Do not add a clear. |
| `ProjectedQuadEffect.unknown10[68]` | Cleared by `AllocateEffect`; constructor/drawing leave this interval alone. |
| `PadInput.unknown06` | Whole actor/pad resets clear it; input/history updates leave it alone. The equipment screen's local pad is not initially cleared. |
| `GameSaveState.unknown10[4]/unknown16[2]` | Cleared/serialized with the save, and included in the first 24-byte checksum sample; no option consumer interprets them. |
| `GameSaveState.unknown7d5[9]` | The 30-byte carried-inventory clear reaches these bytes; item accesses use only the preceding 21 slots. Serialized with the save. |
| `TrialMenuImageLayout.unknown0e[2]` | Retained in the 16-byte stride; the renderer does not read them. Ordinary field alignment alone would not retain that stride. |
| `TrialMapCell.unknown9` | Decode/preview setup clears it, and whole-cell copies carry it; no interpreted reader. |
| `TrialTerrainLightSamples.unknownb` | Cleared with the cache; none of the eleven shade channels use it. |
| `TrialEditorMission.unknown027f/unknown0a80/unknown1f50` | Full 8 KiB resets and copies include these spans; the sampled checksum skips them. All 32 presets have zero in the first two spans, but thirteen have nonzero final tails, including old resource paths. Keep all three spans. |
| `ActorUnknownE848/ActorUnknownE84C` | Player input resets the pointer to zero and integer to `INT_MAX`; placement removal compares/clears the pointer. No recovered candidate update or interpretation of the integer. |
| `OrderingPageStorage.unidentified` | Both drawing pages have a 64-byte prefix before their 2,048 active tags. Startup clears the complete allocation; initialization passes only the tag origins to the ordering descriptors. The prefixes' original types and purpose remain unknown. |

The latest source hashes, static file statistics and comparisons are retained in
`.build/opaque-field-review-20261210/`; earlier specific reviews above remain
applicable. This classification does not resolve the global capacity questions
or either source-form debt below.

## Known source-recovery debt

- `src/trial/menulay.bin/progress_save.c`: review the local volatile views used
  to order the input-repeat reset and page-initialization handoff. Their ordering
  is established; whether the qualifiers represent the source remains open.
  Ordinary 2.7.2 compilation does not explain the entry: it still hoists the flag
  load, changes switch data and grows the function to 5,508 bytes. The pinned
  2.8.1 ordinary form retains only twelve differing entry words. Neither replaces
  the matching source or justifies a compiler-profile exception.
  A common control-record view covering repeat and initialization also fails:
  it retains load-before-reset ordering and adds four text bytes. Disjoint
  constant-offset fields do not force a scheduler dependency. See
  `.build/progress-control-record-20261205/evidence.json`; no shared record or
  volatile qualifier is thereby established as original source.
  An ordinary initialization-flag consumption loop also emits the ordinary-if
  entry: 5,144 text bytes, twelve differing words, exact suffix from 0x800d1434
  and exact 236-byte switch data. It is rejected; see
  `.build/progress-save-consume-20261210/evidence.json`.
  Reading the request into an ordinary local before the repeat reset also
  produces exactly the previous rejected 5,144-byte ordinary entry, including
  the twelve differing entry words and exact switch data. The reversed source
  order normalizes to the same scheduled result; see
  `.build/progress-entry-snapshot-20261211/evidence.json`.
  Limiting volatile declarations to the loadable menu module also fails as a
  general interface explanation. Four direct consumers match, including this
  function, but UpdateTrialResults grows from 864 to 868 bytes because its flag
  store leaves the original jump delay slot. This is a separate counterexample
  from the resident loop; see
  `.build/progress-overlay-declarations-20261211/evidence.json`. No qualifiers
  are moved into a shared header, and the local source-form debt stays open.
  A complete ordinary page-initialization helper also reduces to the same
  twelve-word entry mismatch. Disabling the first scheduling pass reproduces
  the entry diagnostically, but changes the body to 5,100 bytes and changes the
  switch addresses. This identifies the relevant pass, not an original-object
  compiler profile. GCC's volatile-resource conflict checks explain the
  results-page delay-slot counterexample independently of source ordering.
  See `.build/progress-source-form-20261211/evidence.json`.
- `src/trial/datamng.bin/actor_input.c`: the category-10 combat branch uses
  `ActorNearestDistance = ActorNearestDistance` to reproduce a discarded read.
  The matching compiler removes its store after allocation. The original source
  spelling remains unknown; the earlier conditional-value candidate loses four
  bytes and adds a second category test. Keep this explicit reconstruction under
  review rather than treating the entire actor input dispatcher as humanised.
  A complete conditional-value expression and an early-return value helper also
  fail (6280/6288 bytes); both retain a common store instead of the original
  branch-local stores. See .build/trial-radar-humanisation-20261205/.
  Passing the prior accumulator into the policy also retains a common store
  (6272 bytes); a conditional update with stores only in the changing arms loses
  the discarded read (6276 bytes). See .build/trial-radar-policy-20261205/. Neither
  closes this debt, and the older ignored-return update helpers are already
  rejected rather than a fresh avenue to retry.
  Taking the signed minimum with the no-distance sentinel also fails: the
  compiler retains an extra comparison/store, producing 6,320 bytes. See
  `.build/trial-radar-minimum-20261205/evidence.json`; this is not an explanation
  for the original discarded read.
  Grouping radar publication with real weapon preparation also fails: 6,308
  bytes, a duplicated weapon test and a shared alerted/nonpositive store. The
  discarded read remains in different registers. See
  `.build/trial-combat-prepare-20261210/evidence.json`; the matching source stays
  unchanged, and this candidate does not close the debt.
  Extending that operation through the combat callback, attack filtering and
  lost-sight updates also fails: 6,312 bytes, the same duplicated weapon test
  and common radar store, plus a changed saved-register lifetime for input.
  The original 408-byte frame remains, but the discarded read still uses the
  wrong register pair. See `.build/trial-combat-step-20261211/evidence.json`;
  this complete-operation extension should not be retried as a new hypothesis.
  Further value-selection forms also fail: caching the raw category retains
  6,292 bytes but changes sixteen words; a complete output-parameter getter
  changes seventeen words at the same size. Separating selection/publication
  retains a writeback, and an optional output result adds a stack slot. Shared
  minimum-distance accumulation does not fold the no-distance limit under this
  compiler. A complete output macro can reproduce the discarded-read branch,
  but retains the nonpositive writeback and grows four bytes; dropping that
  fallback would just hide the current reconstruction. These are rejected
  diagnostic forms, not new humanisation coverage. See
  `.build/radar-source-form-20261211/evidence.json`.

The ordinary-list-exit edit-list draft remains in Git history at d8f757d. Its
data operations agree by corresponding block, but its different block order
does not provide an alternative byte match.

## Remaining review

The user has requested plausible, human-written C replacements for both source
forms above. They remain active recovery work, not accepted exceptions. There
is no separate unread-function queue after the final reconciliation. Unknown
original names/types and preserved interobject gaps remain documented limitations
rather than invented recovery.

Review names, types, constants, arithmetic and control flow against the original
instructions, callers and data. The existing attack-setup one-shot block has
meaningful rejection exits; hardware GTE assembly and the movie poll timeout
also require semantic review, not automatic removal because a scanner finds
them. Document original unused stack intervals without inventing their types.

Verify source changes by byte comparison with the pinned compiler. Required
`check-all` and build-tool `test` checks remain the commit gates. No runtime
checks, emulation, replay fixtures or release work are part of humanisation.
