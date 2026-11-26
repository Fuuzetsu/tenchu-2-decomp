#ifndef TENCHU2_TRIAL_MENU_OVERLAY_H
#define TENCHU2_TRIAL_MENU_OVERLAY_H

#include "trial_menu.h"
#include "motion.h"

extern ModelHeader *TrialMenuPreviewModelData[3];
extern ModelInstance *TrialMenuPreviewModels[3];
extern MotionManager TrialMenuPreviewMotions[3];
extern MotionRegistry TrialMenuPreviewRegistry[4];
extern TrialEditorMissionRecord (*TrialMenuPresetRecords)[3];
extern unsigned char TrialMenuPresetUnlockProgress;
extern unsigned char TrialMenuOfficePresetUnlockProgress;
extern unsigned char TrialMenuPresetEditUnlockProgress;
extern short TrialMenuPresetUnlockSequence[6];
extern unsigned short TrialMenuPresetUnlockHeld[6];
extern short TrialMenuOfficePresetUnlockSequence[9];
extern short TrialMenuPresetEditUnlockSequence[7];
extern short TrialMenuTitleSelection, TrialMenuTitleSlideTicks;
extern TrialMenuImageLayout TrialMenuTitleLayout[7];
extern short TrialMenuBriefingCharacter, TrialMenuBriefingInputDisabled;
extern short TrialMenuSelectedCharacter, TrialMenuPlayedPreset;
extern short TrialMenuResultsInputDisabled;
extern TrialMenuImageLayout TrialMenuBriefingLayout[12];
extern TrialMenuImageLayout TrialMenuResultsLayout[17];
extern unsigned char *TrialMenuPresetCodeSeeds;
extern char TrialMenuRecordCode[32];
extern char TrialMenuRecordAlphabet[64];

void DrawTrialRecordCode(char *text, short x, short y, int color);
int BuildTrialRecordCode(TrialEditorMissionRecord *record, unsigned char mission, unsigned char seed);

void CheckTrialPresetUnlockCode(void);
void CheckTrialOfficePresetUnlockCode(void);
void CheckTrialPresetEditUnlockCode(void);
void CheckTrialMenuUnlockCodes(void);

#endif
