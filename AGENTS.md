# Development contract

- The goal is a complete, readable, matching decompilation of Japanese Tenchu 2
  (SLPS-03040), beginning with GAME.EXE and continuing through every executable
  and loadable code module. A scaffold or one completed executable is not completion.
- Read PLAN.md and the implementation before choosing work. Keep results,
  evidence, unresolved boundaries and next steps current.
- Consult ../tenchu-decomp, ../tenchu-shinobi-gaisen-pc,
  ../tenchu-decomp-glitch-research and ../tenchu-viewer read-only. Record paths
  and revisions for imported code and knowledge in SOURCES.md.
- There are no known T2 debug symbols. T1 function names, types and implementations
  are candidates, not proof: verify normalized instructions and T2 callers/data.
- Preserve arithmetic, operation order, ABI, collision, AI, RNG, animation and
  gameplay glitches. Use readable scalar C, avoiding compiler-only scaffolding.
- Use the pinned Nix toolchain. Keep raw assembly coverage, verified C coverage,
  humanisation and runtime verification separate in reports.
- Run ./dev.sh ./Build check-all and ./dev.sh ./Build test before implementation
  commits. Check Python formatting/lint. This is a C/Python matching project,
  not a Rust workspace; Cargo checks apply only if Rust is introduced.
- Never commit game binaries/assets, disc images, BIOS, captured RAM or generated
  build/disassembly/decompiler outputs. Those belong in ignored directories.
- Reuse the existing BizHawk capture/replay workflow for ordinary-play evidence;
  do not treat an instruction fixture, scripted route or byte-copy scaffold as
  proof of ordinary play or complete source recovery.
- Commit coherent verified increments as Codex. Do not modify sibling repositories.
