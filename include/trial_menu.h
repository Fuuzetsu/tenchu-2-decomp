#ifndef TENCHU2_TRIAL_MENU_H
#define TENCHU2_TRIAL_MENU_H

#include "trial_editor.h"
#include "graphics.h"

/* The menu copies this entire 0x80-byte slice at mission offset 0x200.
 * Unknown bytes and record fields keep their original storage and behavior. */
typedef struct TrialMenuMissionSettings {
    unsigned int unknown00;
    short map;
    unsigned short flags;
    short character_option, time_limit_seconds;
    unsigned char unknown0c[0x34];
    TrialEditorMissionRecord records[3];
    unsigned char unknown70[4];
    short unknown74;
    unsigned char unknown76[10];
} TrialMenuMissionSettings;

extern TrialMenuMissionSettings TrialMissionSettingsData, TrialMenuWorkingSettings;
extern TrialMenuMissionSettings *TrialMenuSelectedSettings;
extern char *TrialMenuSelectedPath;
extern char TrialMenuMissionPath[], TrialMenuName[64], TrialMenuInitialName[8];
extern GsSPRITE TrialMenuNameSprite;
extern short TrialMenuNameLength, TrialMenuRecordIndex, TrialMenuRestoreStatus;
extern short TrialMenuSettingsChanged;
extern int TrialMenuPage, TrialMenuPageResult, TrialMenuNextPage, TrialMenuPreviousPage;
extern int TrialMenuEntryMode, TrialMenuInitializePage, TrialMenuRefreshPage;
extern int TrialMenuSwitchPending, TrialMenuTransitionStarted;
extern short TrialMenuRepeatTicks, TrialMenuExitHeldTicks;
extern unsigned short TrialMenuInput, TrialMenuPreviousInput, TrialMenuPressedInput;
extern unsigned int TrialMenuStatus[2];
extern GsIMAGE TrialMenuImages[];
extern GsSPRITE *TrialMenuSprites[];
extern GsBG *TrialMenuBackground, *TrialMenuPageBackground;
extern char TrialMenuMusicPath[], TrialMenuBackgroundFormat[];
extern char TrialMenuImageDirectory[], TrialMenuDefaultBackgroundPath[];

int RunTrialMenu(int entry_mode);
void InitTrialMenuPage(int page);
void TrialMenuEntryHook(int active); /* Original deliberately empty entry. */
void FillTrialMenuSpaces(char *text, int bytes);
GsSPRITE *GetTrialMenuSprite(int index);
GsBG *GetTrialMenuBackground(int index);
void DrawTrialMenuFade(int shade);

/* Page numbers are verified dispatch identities. Their complete handlers and
 * individual UI roles remain separate recovery work. Most live in menulay.bin. */
int UpdateTrialMenuPage0(void);
int UpdateTrialMenuPage1(void);
int UpdateTrialMenuPage2(int starting_mission);
int UpdateTrialMenuPage3(void);
int UpdateTrialMenuPage4(void);
int UpdateTrialMenuPage5(void);
int UpdateTrialMenuPage6(void);
int UpdateTrialMenuPage7(int mode);
int UpdateTrialMenuPage8(void);
int UpdateTrialMenuPage9(void);
void LoadTrialMenuPreview(TrialMenuMissionSettings *settings);

#endif
