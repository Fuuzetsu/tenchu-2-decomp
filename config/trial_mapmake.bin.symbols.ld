/* JP trial map-building overlay; inherited main-image symbols and GP. */
INCLUDE "config/trial.exe.symbols.ld"

PROVIDE(TrialEditorActorKinds = 0x8007b06c);
PROVIDE(TrialEditorCursor = 0x80084300);
PROVIDE(TrialEditorEye = 0x800bcc10);
PROVIDE(TrialEditorTarget = 0x800bcc20);
PROVIDE(TrialEditorRotation = 0x80084308);
PROVIDE(TrialEditorViewDirection = 0x80083e8c);
PROVIDE(TrialEditorDirectionMap = 0x800d4070);
PROVIDE(PackTrialMap = 0x800cc3bc);
PROVIDE(FindTrialEditorActorKind = 0x800cc41c);
PROVIDE(ApplyTrialTerrainVariant = 0x800d3b64);
PROVIDE(CycleTrialTerrainVariant = 0x800d3bb0);
PROVIDE(GetTrialEditorCursorPosition = 0x800d3d54);
PROVIDE(RotateTrialEditorVectorY = 0x800d3da8);
PROVIDE(RotateTrialEditorVectorX = 0x800d3e7c);
PROVIDE(GetTrialPatrolPosition = 0x800d3f50);
PROVIDE(CanTrialPatrolStep = 0x800ce35c);
PROVIDE(ValidateTrialPatrols = 0x800ce234);
PROVIDE(UpdateTrialEditorView = 0x800d3a44);
PROVIDE(RemapTrialEditorInput = 0x800d3b20);
