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

enum TrialMenuPlayListPhase {
    TRIAL_PLAY_LIST_SELECT,
    TRIAL_PLAY_LIST_BEGIN_READ,
    TRIAL_PLAY_LIST_WAIT_READ
};
extern short TrialMenuPlayListIndex, TrialMenuPlayListPhase;
extern short TrialMenuPlayListSelection, TrialMenuPlayListFirst;
extern TrialMenuImageLayout TrialMenuPlayListLayout[14];
extern const char TrialMenuPresetPathFormat[], TrialMenuPresetDirectory[];
int UpdateTrialMenuCardTransfer(unsigned short *phase);

enum TrialMenuEditListPhase {
    TRIAL_EDIT_LIST_SELECT = 0,
    TRIAL_EDIT_LIST_ACTION = 1,
    TRIAL_EDIT_LIST_DELETE = 2,
    TRIAL_EDIT_LIST_COPY_PORT = 3,
    TRIAL_EDIT_LIST_PASSWORD = 5
};
extern short TrialMenuEditListIndex, TrialMenuEditListPhase;
extern short TrialMenuEditListSelection, TrialMenuEditListFirst;
extern TrialMenuImageLayout TrialMenuEditListLayout[15];
extern int TrialMenuCopySourcePort;
extern int TrialMenuCopyNoticePort;
extern char TrialMenuMissionFilePrefix[TRIAL_MISSION_FILE_PREFIX_LENGTH + 1];
extern char TrialMenuCopyMusicPath[];
void InitTrialProgressSaveHeader(MenuCardFileHeader *header, const char *title);

enum TrialProgressSavePhase {
    TRIAL_PROGRESS_INIT = 0,
    TRIAL_PROGRESS_SYNC = 1,
    TRIAL_PROGRESS_CHECK = 2,
    TRIAL_PROGRESS_CREATE_WAIT_FIRST = 6,
    TRIAL_PROGRESS_CREATE_WAIT_SECOND = 7,
    TRIAL_PROGRESS_CREATE = 8,
    TRIAL_PROGRESS_WRITE = 10,
    TRIAL_PROGRESS_COMPLETE = 11,
    TRIAL_PROGRESS_FAILED = 12,
    TRIAL_PROGRESS_UNFORMATTED = 13,
    TRIAL_PROGRESS_CONFIRM_FORMAT = 14,
    TRIAL_PROGRESS_FORMAT_WAIT_FIRST = 15,
    TRIAL_PROGRESS_FORMAT_WAIT_SECOND = 16,
    TRIAL_PROGRESS_FORMAT_WAIT_THIRD = 17,
    TRIAL_PROGRESS_FORMAT = 18,
    TRIAL_PROGRESS_FORMAT_FAILED = 19,
    TRIAL_PROGRESS_FORMAT_COMPLETE = 20,
    TRIAL_PROGRESS_CONFIRM_OVERWRITE = 21,
    TRIAL_PROGRESS_FULL = 22,
    TRIAL_PROGRESS_MISSING = 23,
    TRIAL_PROGRESS_CONFIRM_CREATE = 24,
    TRIAL_PROGRESS_CONFIRM_ABANDON = 25,
    TRIAL_PROGRESS_INSERT_CARD = 26,
    TRIAL_PROGRESS_WAIT_EXIT = 27,
    TRIAL_PROGRESS_FINISHED = 28
};
extern int TrialProgressSavePhase, TrialProgressSaveTicks, TrialProgressSaveChoice;
extern unsigned char *TrialProgressSaveBuffer;
extern const char TrialProgressSavePortLabel[];
extern const char TrialProgressSaveFileName[13], TrialProgressSaveTitle[];
int UpdateTrialProgressSave(void);

enum TrialMenuFileAction {
    TRIAL_FILE_ACTION_NONE,
    TRIAL_FILE_ACTION_EDIT,
    TRIAL_FILE_ACTION_DELETE,
    TRIAL_FILE_ACTION_COPY,
    TRIAL_FILE_ACTION_CANCEL
};
extern short TrialMenuFileActionSelection, TrialMenuFileActionInputDisabled;
/* Accepted destinations are the zero-based card port plus one. */
enum TrialMenuCopyPortResult {
    TRIAL_COPY_PORT_PENDING = 0,
    TRIAL_COPY_PORT_1 = 1,
    TRIAL_COPY_PORT_2 = 2,
    TRIAL_COPY_PORT_CANCEL = 3
};
extern short TrialMenuCopyPortSelection, TrialMenuCopyPortInputDisabled;
int UpdateTrialFileActionMenu(void);
int UpdateTrialCopyPortMenu(void);
enum TrialMenuDeletePhase {
    TRIAL_DELETE_ASK,
    TRIAL_DELETE_CONFIRM,
    TRIAL_DELETE_WAIT_FIRST,
    TRIAL_DELETE_WAIT_SECOND,
    TRIAL_DELETE_EXECUTE,
    TRIAL_DELETE_COMPLETE,
    TRIAL_DELETE_FAILED
};
extern short TrialMenuDeleteSelection, TrialMenuDeletePhase;
int UpdateTrialDeleteMenu(void);
int DrawTrialCardCopying(int port);
int DrawTrialCopyCardMissing(int port);
int DrawTrialCardCopyFailure(int port);
int DrawTrialCardCopyComplete(int port);

void DrawTrialRecordCode(char *text, short x, short y, int color);
int BuildTrialRecordCode(TrialEditorMissionRecord *record, unsigned char mission, unsigned char seed);

void CheckTrialPresetUnlockCode(void);
void CheckTrialOfficePresetUnlockCode(void);
void CheckTrialPresetEditUnlockCode(void);
void CheckTrialMenuUnlockCodes(void);

#endif
