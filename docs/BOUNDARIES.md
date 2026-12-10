# Code and data boundaries

This records the remaining ownership distinctions after TRIAL's main was
recovered on 2026-12-11. Exact full-image rebuilding preserves uncovered bytes;
it does not turn those bytes into recovered source. SDK/CRT implementations and
bitmap artwork stay outside the game-source recovery queue.

## Executable startup

All five executable startup transfers now lead to matching authored main
functions. TRIAL's main follows CRT startup, so its game range is disjoint.
`config/regions.json` and the progress tools record that exception explicitly.

| Image | Startup transfer | Authored main |
| --- | --- | --- |
| Boot | `8002e6f8: jal` | `80016038` |
| GAME | `8008115c: jal` | `80066244` |
| MENU | `8012bba0: jal` | `8010f87c` |
| SAVE | `801adc9c: jal` | `8019401c` |
| TRIAL | `8005966c: j` | `8005967c` |

A static scan from each primary game range's end through the preserved library
and startup span found only these five direct J/JAL transfers to reviewed game
function entries. The three movie modules' library tails contain no such
transfers. This checks a useful boundary failure mode; it does not prove the
absence of unreferenced code or indirect transfers.

## Preserved assets and library data

- The three movie modules retain Sony MDEC/VLC code, diagnostics and tables.
  Game streaming functions and their decoder workspaces have source owners;
  library implementations remain external dependencies.
- `StoryCustomGlyphs` at `game/event.bin:800d7444` is 356 bytes of glyph records
  and a short terminator. The missing-glyph overlap with the following table is
  preserved. The glyph bits remain an asset.
- MENU, SAVE and TRIAL retain ASCII/custom glyph bits and memory-card icon
  palettes/frames. The progress-save icon at
  `trial/menulay.bin:800d4204..800d43a4` is likewise an asset.
- The large unowned executable diagnostic/table spans belong to the preserved
  libraries. Their presence does not create an SDK decompilation queue.

The repeated 42-byte sequence now has a shared, neutrally named C owner,
`MenuRetainedByteSequence`. Its copies are at MENU `80130790`, SAVE `801b1a30`
and TRIAL `8007a620`. The ordered bytes are identical; their purpose and the
original declaration's extent remain unknown. No recovered direct reference or
aligned pointer into the sequences was found. The two following zero bytes stay
separate. This is not evidence for a glyph or item mapping.

The final module census leaves the following file bytes outside source owners.
The zero gaps are between independently bounded objects; no original declaration
is inferred merely to absorb them. The five other interobject bytes are detailed
below. These preserved bytes receive no recovered-source credit.

| Module | Preserved bytes | Classification |
| --- | ---: | --- |
| `game/datamng.bin` | 31 | Zero gaps |
| `game/event.bin` | 426 | 356 glyph bytes, three interobject bytes, 67 zero-gap bytes |
| `trial/datamng.bin` | 29 | Two interobject bytes and 27 zero-gap bytes |
| `trial/mapmake.bin` | 89 | Zero gaps |
| `trial/menulay.bin` | 433 | 416 icon bytes and 17 zero-gap bytes |
| Each of the three movie modules | 7,002 | 6,982 library/diagnostic/table bytes and 20 zero-gap bytes |

## Unexplained interobject storage

Keep these distinctions visible rather than extending nearby declarations:

- `trial/datamng.bin:800cc50a` contains two nonzero bytes after the six-byte
  alert-duration initializer. The matching code copies only three shorts into
  its local array; those two image bytes are not a fourth duration.
- `game/event.bin:800d114d` contains three nonzero bytes after the portrait
  format's terminating NUL and before aligned code. They are not extra string
  content.
- All five executables now own the 64 bytes after CameraReferenceView as the
  opaque prefix of the first
  ordering page. The same 64-byte prefix precedes the second active list; each
  page contains 2,048 active tags. This paired storage layout reproduces both
  origins and the complete interval to the drawing packets. It does not prove
  the prefixes' original types or purpose.
- `trial/mapmake.bin:800d43f4..800d4558` now has the opaque byte-array owner
  `TrialEditorUnidentifiedStorage`. The 356 bytes are all zero; no recovered
  consumer establishes original objects, types or purpose. Smaller zero
  intervals remain between independently owned objects in the executables
  and modules.

Physical storage owners added for actor registries, terrain arrays, card caches
and paths record inferred extents separately from logical capacities. They do
not change unchecked indexing, scans or formatting, and they do not establish
the original declaration spelling.

Static scan metadata and the current uncovered-span census are kept locally in
`.build/remaining-boundaries-20261211/`; startup and table comparisons are in
`.build/trial-startup-20261211/` and
`.build/retained-menu-byte-table-20261211/`. The later paired ordering-page
ownership is recorded in `.build/ordering-page-storage-20261211/`; the opaque
editor interval is recorded in `.build/editor-unidentified-storage-20261211/`.
The final census in `.build/final-review-census-20261211/unowned-spans.json`
contains no newly uncovered intervals: relative to the earlier boundary census,
the paired ordering-page owners remove 320 BSS bytes and the editor owner removes
356 file bytes. Executable library tails and the earlier bounded reference-scan
limitations remain as described above.
No game runtime verification is used.
