# Humanisation coverage and source constraints

All 1,501 inventoried game C function instances have matching, reviewed source
across the thirteen images. Review covers 1,135 function-bearing image units
using 744 distinct C files, plus 579 distinct data/storage C files. The twenty
handwritten game assembly instances (six distinct sources) are reviewed
separately. The 36 existing SDK C instances are outside this scope.

There are no known unmatched game functions, unread function units or remaining
source-form exceptions. Names and types are reconstructions: matching the bytes
does not recover the developers' original spelling or establish meanings for
uninterpreted fields. [BOUNDARIES.md](BOUNDARIES.md) records preserved assets,
libraries and interobject storage.

## Source and layout constraints

Unaccessed local arrays preserve measured intervals in original stack frames,
following the Tenchu 1 approach. Source comments identify those intervals without
inventing original types or purposes. Physical global-storage extents likewise
remain distinct from logical array capacities. Removing storage or tightening
unchecked indexing can change the original behavior or layout.

The handwritten GTE/scratchpad implementations retain their hardware operations.
The single-pass block in [attack setup](../src/shared/actor_attack_start.inc) has
real rejection exits. These are intentional source forms, not pending C rewrites.

Two compiler-sensitive idioms warrant keeping their explanations outside the
source:

- [Progress-save](../src/trial/menulay.bin/progress_save.c) initializes an ordinary
  default page result and returns it at the end. That initializer participates in
  the first scheduling pass, preserving reset-before-flag-read order, then is
  substituted at the return and deleted during local allocation. Replacing it
  with a literal return changes the entry instructions. Ordinary global accesses
  match all 5,144 text bytes, 236 switch-table bytes and the 104-byte frame.
- [Trial actor input](../src/trial/datamng.bin/actor_input.c) uses a complete
  lvalue-output radar policy. Its preservation branches precede the default alert;
  passing the accumulator as the output lets the compiler delete two redundant
  writebacks separately after allocation. Ordinary inline return/output-pointer
  forms or a do/while wrapper change the generated code. The complete policy
  matches all 6,292 text bytes and the 408-byte frame.

## Opaque field decisions

These members have been reviewed against their recovered consumers. An opaque
name records missing original meaning; it is not a request to invent a name or
remove storage. Whole-object copies and checksum reads are distinguished from
code that interprets a value.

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

## Evidence and maintenance

The final review reconciliation covered 1,309 instances in earlier per-function
notes, 129 in explicitly scoped subsystem reviews and 63 in a fresh read-through.
These disjoint categories total 1,501; they are review records, not additional
functions. The final source-form fixes are commits `3289909` (radar) and `7ea7aee`
(progress-save). Both passed all thirteen exact image comparisons and build-tool
checks.

The detailed review and comparison journals remain in Git history at `7ea7aee`
(`git show 7ea7aee:docs/HUMANISATION.md` and `git show 7ea7aee:SOURCES.md`).
Generated compiler traces, review censuses and comparison outputs stay in ignored
local `.build/` directories. They are not build dependencies.

Use the pinned compiler and byte comparisons for source changes, with the
`check-all` and build-tool `test` gates described in
[CONTRIBUTING.md](../CONTRIBUTING.md). Do not add or run game runtime checks,
emulation or capture/replay validation.
