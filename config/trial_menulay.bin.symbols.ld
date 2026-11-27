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
PROVIDE(TrialMenuPlayListIndex = 0x800d3dac);
PROVIDE(TrialMenuPlayListPhase = 0x800d3dae);
PROVIDE(TrialMenuPlayListSelection = 0x800d3db0);
PROVIDE(TrialMenuPlayListFirst = 0x800d3db2);
PROVIDE(TrialMenuPlayListLayout = 0x800d3db4);
PROVIDE(TrialMenuPresetPathFormat = 0x800cc374);
PROVIDE(TrialMenuPresetDirectory = 0x800cc384);
PROVIDE(UpdateTrialMenuCardTransfer = 0x800d2b24);
PROVIDE(TrialMenuFileActionSelection = 0x800d4164);
PROVIDE(TrialMenuFileActionInputDisabled = 0x800d4166);
PROVIDE(TrialMenuCopyPortSelection = 0x800d4168);
PROVIDE(TrialMenuCopyPortInputDisabled = 0x800d416a);
PROVIDE(UpdateTrialFileActionMenu = 0x800cfda8);
PROVIDE(UpdateTrialCopyPortMenu = 0x800d0060);
PROVIDE(DrawTrialCardCopying = 0x800d07a4);
PROVIDE(DrawTrialCopyCardMissing = 0x800d081c);
PROVIDE(DrawTrialCardCopyFailure = 0x800d08f8);
PROVIDE(DrawTrialCardCopyComplete = 0x800d0960);
PROVIDE(TrialMenuDeleteSelection = 0x800d416c);
PROVIDE(TrialMenuDeletePhase = 0x800d416e);
PROVIDE(UpdateTrialDeleteMenu = 0x800d0308);
PROVIDE(MemCardDeleteFile = 0x80076ad0);
PROVIDE(TrialMenuEditListIndex = 0x800d3e94);
PROVIDE(TrialMenuEditListPhase = 0x800d3e96);
PROVIDE(TrialMenuEditListSelection = 0x800d3e98);
PROVIDE(TrialMenuEditListFirst = 0x800d3e9a);
PROVIDE(TrialMenuEditListLayout = 0x800d3e9c);
PROVIDE(InitTrialProgressSaveHeader = 0x800d2814);
PROVIDE(TrialProgressIconPalette = 0x800d4204);
PROVIDE(TrialProgressIconFrames = 0x800d4224);
PROVIDE(TrialMenuMissionFilePrefix = 0x800cc4b4);
PROVIDE(TrialMenuCopyMusicPath = 0x800cc4c4);
