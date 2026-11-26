#ifndef TENCHU2_TRIAL_MENU_H
#define TENCHU2_TRIAL_MENU_H

#include "trial_editor.h"
#include "graphics.h"

/* The menu copies this entire 0x80-byte slice at mission offset 0x200.
 * Unassigned bytes keep their original storage and behavior. */
typedef struct TrialMenuMissionSettings {
    unsigned int unknown00;
    short map;
    unsigned short flags;
    short character_option, time_limit_seconds;
    unsigned char unknown0c[0x38];
    TrialEditorMissionRecord records[3];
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
extern int TrialMenuSwitchPending, MenuCardSkipNextScan;
extern short TrialMenuRepeatTicks, TrialMenuExitHeldTicks;
extern unsigned short TrialMenuInput, TrialMenuPreviousInput, TrialMenuPressedInput;
/* These are the card service flags consumed by the menu transition code. */
extern unsigned int MenuCardFlags[2];
extern GsIMAGE TrialMenuImages[68];
extern GsSPRITE *TrialMenuSprites[68];
extern GsBG *TrialMenuBackground, *TrialMenuPageBackground;
extern char TrialMenuMusicPath[], TrialMenuBackgroundFormat[];
extern char TrialMenuImageDirectory[], TrialMenuDefaultBackgroundPath[];
extern char TrialMenuModulePath[], TrialMapEditorModulePath[];
extern char TrialMenuFontArchivePath[], TrialMenuImageArchivePath[];
/* The font index expands each byte-swapped starting code into count glyphs. */
typedef struct TrialMenuFontRange {
    unsigned short code, count;
} TrialMenuFontRange;
extern unsigned char *TrialMenuFontArchive;
extern TrialMenuFontRange *TrialMenuFontRanges;
extern int TrialMenuFontGlyphCount;
extern RECT TrialMenuFontRegions[2];

void RunTrialSession(void);
void LoadTrialMenu(void);
void InitTrialMenuResources(void);
void RestoreTrialMenuResources(void);
void FreeTrialMenu(void);
void FreeTrialMenuResources(void);
void LoadTrialMenuImages(void);
void SelectTrialMenuFontTable(int index);
void SetTrialMenuFontRegions(RECT *regions);
void TrialSessionStartHook(void); /* Original deliberately empty entries. */
void TrialSessionEndHook(void);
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

/* Reviewed callers; complete implementations remain separate recovery work. */
void InitTrialMenuPreviews(void);
void FreeTrialMenuPreviews(void);
short RunTrialMapEditor(void);
void UpdateTrialMissionRecord(void);
void ResetTrialMenuSettings(TrialMenuMissionSettings *settings);
void TrimTrialMenuSpaces(char *text, int capacity);
int GetTrialMenuTextEnd(char *text, int capacity);
unsigned short GetTrialMenuFontCode(int index);
void SetTrialMenuTextMode(short mode);
void UpdateTrialMenuButtonHints(short first, short second, short third);
short SetTrialMenuImageArchive(void *data);

#endif
