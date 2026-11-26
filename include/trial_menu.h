#ifndef TENCHU2_TRIAL_MENU_H
#define TENCHU2_TRIAL_MENU_H

#include "trial_editor.h"
#include "graphics.h"

/* The menu copies this entire 0x80-byte slice at mission offset 0x200.
 * Unassigned bytes keep their original storage and behavior. */
typedef struct TrialMenuMissionSettings {
    unsigned int file_id;
    short map;
    unsigned short flags;
    short character_option, time_limit_seconds;
    char title[32], author[16], password[8];
    TrialEditorMissionRecord records[3];
    short unknown74;
    unsigned char unknown76[2];
    unsigned int checksum;
    unsigned char unknown7c[4];
} TrialMenuMissionSettings;

/* The editor's sixteen-byte layout extends the shared ten-byte menu layout.
 * The last two bytes are not read by the renderer. */
typedef struct TrialMenuImageLayout {
    unsigned char flags, image;
    short x, y, priority;
    unsigned char divisions, frame;
    unsigned char r, g, b, blend;
    unsigned char unknown0e[2];
} TrialMenuImageLayout;
extern TrialMenuImageLayout TrialMenuPage7Layout[13], TrialMenuSettingsLayout[6];
extern TrialMenuImageLayout TrialMenuPage6Layout[14];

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
/* Normal keyboard pages contain individual two-byte codes. Kanji pages use
 * ranges, expanding each byte-swapped starting code into count glyphs. */
typedef struct TrialMenuFontRange {
    unsigned short code, count;
} TrialMenuFontRange;
extern unsigned char *TrialMenuFontArchive;
extern TrialMenuFontRange *TrialMenuFontRanges;
#define TrialMenuFontCodes ((unsigned short *)TrialMenuFontRanges)
extern int TrialMenuFontGlyphCount;
extern RECT TrialMenuFontRegions[2];
extern char TrialMenuSecondsFormat[], TrialMenuTicksFormat[], TrialMenuNumberFormat[];
extern unsigned short TrialMenuFullWidthCodes[];
extern char TrialMenuWideTextBuffer[];

enum TrialMenuCardMessage {
    TRIAL_CARD_MESSAGE_UNFORMATTED = 6,
    TRIAL_CARD_MESSAGE_UNFORMATTED_DETAIL = 7,
    TRIAL_CARD_MESSAGE_FORMAT_PROMPT = 8,
    TRIAL_CARD_MESSAGE_FULL = 10,
    TRIAL_CARD_MESSAGE_FULL_DETAIL = 11,
    TRIAL_CARD_MESSAGE_READING = 12,
    TRIAL_CARD_MESSAGE_WRITING = 13,
    TRIAL_CARD_MESSAGE_WRITE_COMPLETE = 15,
    TRIAL_CARD_MESSAGE_FORMATTING = 16,
    TRIAL_CARD_MESSAGE_FORMAT_COMPLETE = 17,
    TRIAL_CARD_MESSAGE_FORMAT_FAILED = 18,
    TRIAL_CARD_MESSAGE_READ_FAILED = 19,
    TRIAL_CARD_MESSAGE_WRITE_FAILED = 20,
    TRIAL_CARD_MESSAGE_CHECKING = 22,
    TRIAL_CARD_MESSAGE_CHECKING_DETAIL = 23,
    TRIAL_CARD_MESSAGE_KEEP_INSERTED = 33,
    TRIAL_CARD_MESSAGE_COPY_DESTINATION = 48
};
extern char *TrialMenuCardMessages[], *TrialMenuDigitNames[];
extern int TrialMenuCardActivityTicks, TrialMenuCardPreviousVBlank;

enum TrialMenuDialogResult {
    TRIAL_DIALOG_PENDING = 0,
    TRIAL_DIALOG_ACCEPT = 1,
    TRIAL_DIALOG_DECLINE = 2
};
extern short TrialMenuConfirmationInputDisabled;
extern short TrialMenuConfirmationChoice;
extern char *TrialMenuConfirmationMessages[], *TrialMenuFileMessages[8];

enum TrialMenuFormatPhase {
    TRIAL_FORMAT_ASK = 0,
    TRIAL_FORMAT_CONFIRM = 1,
    TRIAL_FORMAT_WAIT_FIRST = 2,
    TRIAL_FORMAT_WAIT_SECOND = 3,
    TRIAL_FORMAT_EXECUTE = 4,
    TRIAL_FORMAT_COMPLETE = 5,
    TRIAL_FORMAT_FAILED = 6,
    TRIAL_FORMAT_UNFORMATTED_NOTICE = 7
};
extern short TrialMenuFormatPhase;
enum TrialMenuKeyboardCategory {
    TRIAL_KEYBOARD_HIRAGANA = 0,
    TRIAL_KEYBOARD_KATAKANA = 1,
    TRIAL_KEYBOARD_LATIN = 2,
    TRIAL_KEYBOARD_KANJI_INDEX = 3,
    TRIAL_KEYBOARD_SYMBOLS = 4,
    TRIAL_KEYBOARD_KANJI = 5,
    TRIAL_KEYBOARD_CATEGORY_COUNT = 5
};
enum TrialMenuPageId {
    TRIAL_MENU_MISSION_SETTINGS = 5,
    TRIAL_MENU_NAME_ENTRY = 6,
    TRIAL_MENU_RETURN_PREVIOUS = 16
};
extern short TrialMenuKeyboardFirst, TrialMenuKeyboardSelection;
extern short TrialMenuKeyboardCategory, TrialMenuKanjiIndexSelection;
extern short TrialMenuTextCursor, TrialMenuNameAccepted;
enum TrialMenuSettingRow {
    TRIAL_SETTING_TITLE,
    TRIAL_SETTING_AUTHOR,
    TRIAL_SETTING_PASSWORD,
    TRIAL_SETTING_MAP,
    TRIAL_SETTING_OBJECTIVE,
    TRIAL_SETTING_CHARACTER,
    TRIAL_SETTING_STEALTH,
    TRIAL_SETTING_TIME_LIMIT
};
/* Reviewed prefix: the settings page reads twelve individual map gates. */
typedef struct TrialMenuUnlockState {
    unsigned int unknown00;
    unsigned char maps[12];
} TrialMenuUnlockState;
extern TrialMenuUnlockState TrialMenuUnlocks;
extern short TrialMenuSettingRow, TrialMenuSettingsTextPending;
extern char *TrialMenuObjectiveNames[], *TrialMenuCharacterNames[];
extern char *TrialMenuStealthOptions[], *TrialMenuNoLimitText[];
extern char TrialMissionFilePrefix[], TrialMissionFileIdFormat[];
extern char TrialMissionAuthorOpen[], TrialMissionAuthorClose[];
extern char *TrialMenuMapNames[];
/* Entry 0 aliases working settings; entries 2/3 mirror the two card ports. */
extern TrialMenuMissionSettings *TrialMenuMissionLists[];
extern short TrialMenuMissionCounts[];
extern char TrialMenuCardFileNames[2][15][24];
enum TrialMenuCacheOperation {
    TRIAL_CACHE_REMOVE = 1,
    TRIAL_CACHE_PUBLISH = 2
};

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
int UpdateTrialMissionSettings(void);
int UpdateTrialNameEntry(void);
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
void MakeTrialMissionFileName(char *destination);
void PrepareTrialMissionTitle(void);
void CopyTrialMissionCardTitle(TrialEditorMission *mission);
unsigned int CalculateTrialMissionChecksum(const TrialEditorMission *mission);
void UpdateTrialMissionCache(int operation, short port, short index);
void TrimTrialMenuSpaces(char *text, int capacity);
int GetTrialMenuTextEnd(char *text, int capacity);
unsigned short GetTrialMenuFontCode(int index);
int DrawTrialMenuTextSpan(char *text, short x, short y, short bytes);
int DrawCenteredTrialMenuText(char *text, short x, short y, short limit);
int DrawTrialMenuTime(int time, short x, short y, short ticks);
int DrawTrialMenuNumber(int number, short x, short y);
char *ExpandTrialMenuAscii(char *text);
int DrawTrialCardChecking(int port);
int DrawTrialCardReading(int port);
int DrawTrialCardWriting(void);
int DrawTrialCardReadFailure(void);
int DrawTrialCardWriteFailure(void);
int DrawTrialCardWriteComplete(void);
int DrawTrialCardFull(void);
void DrawTrialCardActivity(void);
int UpdateTrialConfirmation(char *message, char *detail, short *choice);
int PollTrialConfirmation(int mode);
int UpdateTrialOverwriteConfirmation(void);
int UpdateTrialDefaultConfirmation(void);
void DrawTrialMenuImageLayout(TrialMenuImageLayout *layout);
int UpdateTrialCardFormat(int copy_destination);
void SetTrialMenuTextMode(short mode);
void UpdateTrialMenuButtonHints(short first, short second, short third);
short SetTrialMenuImageArchive(void *data);

#endif
