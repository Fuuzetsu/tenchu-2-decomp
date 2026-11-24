/* JP trial map-building overlay; inherited main-image symbols and GP. */
INCLUDE "config/trial.exe.symbols.ld"

PROVIDE(TrialEditorActorKinds = 0x8007b06c);
PROVIDE(TrialEditorCursor = 0x80084300);
PROVIDE(PackTrialMap = 0x800cc3bc);
PROVIDE(FindTrialEditorActorKind = 0x800cc41c);
PROVIDE(ApplyTrialTerrainVariant = 0x800d3b64);
PROVIDE(CycleTrialTerrainVariant = 0x800d3bb0);
PROVIDE(GetTrialEditorCursorPosition = 0x800d3d54);
PROVIDE(RotateTrialEditorVectorY = 0x800d3da8);
PROVIDE(RotateTrialEditorVectorX = 0x800d3e7c);
PROVIDE(GetTrialPatrolPosition = 0x800d3f50);
