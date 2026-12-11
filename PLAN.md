# Project status

Game-code matching and humanisation are complete for the reviewed Japanese
SLPS-03040 scope as of 2026-12-11. There are no known unmatched game functions,
unread function units or remaining source-form exceptions.

The thirteen images contain 1,501 matching game C function instances in 1,135
function-bearing image units (744 distinct C files). Another 579 distinct C
files own game data/storage. Twenty reviewed handwritten assembly instances
remain separate. The 36 existing matching SDK C instances are excluded from
game-code completion.

The final source increment, `7ea7aee`, passes all thirteen exact image comparisons,
61 build-tool tests and Python lint/format checks. Completion means readable
source matching original code/data bytes; runtime validation and releases are
not additional completion gates.

## Maintenance

- Preserve matching arithmetic, operation order, ABI and gameplay glitches.
- Keep source ownership and the function inventories synchronized with changes.
- Record new external code or research provenance in [SOURCES.md](SOURCES.md).
- Before implementation commits, run `./dev.sh ./Build check-all` and
  `./dev.sh ./Build test` with the pinned toolchain.
- Keep original files and generated research/build outputs in ignored directories.

[README.md](README.md) lists per-image coverage and build instructions.
[Humanisation](docs/HUMANISATION.md) records the remaining source/layout constraints;
[boundaries](docs/BOUNDARIES.md) distinguishes preserved libraries, assets and
interobject storage. Unknown original names, types and storage purposes remain
explicit rather than being replaced with invented meanings. SDK recovery is
outside the game-code scope.

The completed development journals are retained in Git history at `7ea7aee`:
`git show 7ea7aee:PLAN.md`. They contain superseded work queues and experiments,
not outstanding tasks.
