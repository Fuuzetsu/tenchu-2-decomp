# Changelog

## Unreleased

- Begin the Japanese Tenchu 2 matching decompilation and pinned Nix environment.
- Extract and verify five executables and eight loadable modules from the user's
  Japanese disc, with byte-identical assembly/link scaffolds for all thirteen.
- Build and verify declared C-generated read-only data, including jump tables,
  at the original addresses while reporting text and data coverage separately.
