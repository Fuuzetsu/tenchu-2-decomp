/* Trial menu overlay inherits the host image's functions and globals. */
INCLUDE "config/trial.exe.symbols.ld"

PROVIDE(CalculateSaveChecksum = 0x800d3b7c);
PROVIDE(TrialMenuPresetUnlockProgress = 0x800d41b0);
PROVIDE(TrialMenuPresetUnlockSequence = 0x800d41b4);
PROVIDE(TrialMenuPresetUnlockHeld = 0x800d41c0);
PROVIDE(TrialMenuOfficePresetUnlockProgress = 0x800d41cc);
PROVIDE(TrialMenuOfficePresetUnlockSequence = 0x800d41d0);
PROVIDE(TrialMenuPresetEditUnlockProgress = 0x800d41e2);
PROVIDE(TrialMenuPresetEditUnlockSequence = 0x800d41e4);
PROVIDE(CheckTrialPresetUnlockCode = 0x800d1060);
PROVIDE(CheckTrialOfficePresetUnlockCode = 0x800d11ec);
PROVIDE(CheckTrialPresetEditUnlockCode = 0x800d1328);
PROVIDE(CheckTrialMenuUnlockCodes = 0x800d13cc);

PROVIDE(TrialMenuTitleSelection = 0x800d3d38);
PROVIDE(TrialMenuTitleSlideTicks = 0x800d3d3a);
PROVIDE(TrialMenuTitleLayout = 0x800d3d3c);

PROVIDE(TrialMenuPreviewRegistry = 0x800d3d18);
PROVIDE(UpdateTrialProgressSave = 0x800d13fc);

PROVIDE(TrialMenuBriefingCharacter = 0x800d3f8c);
PROVIDE(TrialMenuBriefingInputDisabled = 0x800d3f8e);
PROVIDE(TrialMenuBriefingLayout = 0x800d3f90);
PROVIDE(TrialMenuResultsInputDisabled = 0x800d4052);
PROVIDE(TrialMenuResultsLayout = 0x800d4054);
PROVIDE(DrawTrialRecordCode = 0x800d0eb8);
PROVIDE(BuildTrialRecordCode = 0x800d09c8);
PROVIDE(TrialMenuRecordCode = 0x800d43a4);
PROVIDE(TrialMenuRecordAlphabet = 0x800d4170);
