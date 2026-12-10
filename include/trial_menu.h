#ifndef TENCHU2_TRIAL_MENU_H
#define TENCHU2_TRIAL_MENU_H

#include "trial_editor.h"
#include "graphics.h"
#include "menu_card.h"

enum {
    TRIAL_MENU_SPRITE_COUNT = 68,
    TRIAL_MENU_NAME_BYTES = 64,
    /* Inferred from complete adjacent storage intervals; writers are unchecked. */
    TRIAL_MENU_MISSION_PATH_BYTES = 64,
    TRIAL_MENU_WIDE_TEXT_BYTES = 32,
    /* Each cached directory name occupies 24 bytes. */
    TRIAL_CARD_FILENAME_BYTES = 24,
    TRIAL_MISSION_FILE_PREFIX_LENGTH = 15,
    TRIAL_KEYBOARD_ROWS = 5,
    TRIAL_KEYBOARD_VISIBLE_GLYPHS = 65
};

/* Zero permits every character; the other values are actor IDs plus one. */
enum TrialMissionCharacterOption {
    TRIAL_CHARACTER_ANY = 0,
    TRIAL_CHARACTER_RIKIMARU = 1,
    TRIAL_CHARACTER_AYAME = 2,
    TRIAL_CHARACTER_TATSUMARU = 3
};

/* The menu copies this entire 0x80-byte slice at mission offset 0x200.
 * Unassigned bytes keep their original storage and behavior. */
typedef struct TrialMenuMissionSettings {
    unsigned int file_id;
    short map;
    short flags; /* -1 marks a newly created mission before settings are applied. */
    short character_option, time_limit_seconds;
    char title[32], author[16], password[8];
    TrialEditorMissionRecord records[3];
    short format_version;
    unsigned int checksum;
    unsigned char record_code_seeds[3];
} TrialMenuMissionSettings;

/* The editor's sixteen-byte layout extends the shared ten-byte menu layout.
 * The last two bytes are not read by the renderer, but belong to its stride. */
typedef struct TrialMenuImageLayout {
    unsigned char flags, image;
    short x, y, priority;
    unsigned char divisions, frame;
    unsigned char r, g, b, blend;
    unsigned char unknown0e[2];
} TrialMenuImageLayout;
extern TrialMenuImageLayout TrialMenuSaveListLayout[13], TrialMenuSettingsLayout[6];
extern TrialMenuImageLayout TrialMenuKeyboardLayout[14];
/* Retained definitions with no recovered caller; live notices draw directly. */
extern TrialMenuImageLayout TrialMenuRetainedNoticeLayout[2];
extern char TrialMenuRetainedCardTitle[];

/* TrialMissionSettingsData aliases the 128-byte slice at mission offset 0x200. */
extern TrialMenuMissionSettings TrialMissionSettingsData, TrialMenuWorkingSettings;
extern TrialMenuMissionSettings *TrialMenuSelectedSettings;
extern char *TrialMenuSelectedPath;
extern char TrialMenuMissionPath[TRIAL_MENU_MISSION_PATH_BYTES];
extern char TrialMenuName[TRIAL_MENU_NAME_BYTES], TrialMenuInitialName[8];
extern GsSPRITE TrialMenuNameSprite;
extern short TrialMenuNameLength, TrialMenuRecordIndex, TrialMenuRestoreStatus;
extern short TrialMenuSettingsChanged;
extern int TrialMenuPage, TrialMenuPageResult, TrialMenuNextPage, TrialMenuPreviousPage;
extern int TrialMenuEntryMode, TrialMenuInitializePage, TrialMenuRefreshPage;
extern int TrialMenuSwitchPending, MenuCardSkipNextScan;
extern short TrialMenuRepeatTicks, TrialMenuExitHeldTicks;
extern unsigned short TrialMenuInput, TrialMenuPreviousInput, TrialMenuPressedInput;
/* These are the card service flags consumed by the menu transition code. */
extern unsigned int MenuCardFlags[MENU_CARD_PORT_COUNT];
/* Descriptor capacity follows the adjacent sprite table; loading is unchecked. */
extern GsIMAGE TrialMenuImages[TRIAL_MENU_SPRITE_COUNT];
extern GsSPRITE *TrialMenuSprites[TRIAL_MENU_SPRITE_COUNT];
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
extern char TrialMenuWideTextBuffer[TRIAL_MENU_WIDE_TEXT_BYTES];

enum TrialMenuCardMessage {
    TRIAL_CARD_MESSAGE_MISSING = 3,
    TRIAL_CARD_MESSAGE_MISSING_DETAIL = 4,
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
    TRIAL_CARD_MESSAGE_OVERWRITE = 21,
    TRIAL_CARD_MESSAGE_CHECKING = 22,
    TRIAL_CARD_MESSAGE_CHECKING_DETAIL = 23,
    TRIAL_CARD_MESSAGE_INSERT_CARD = 25,
    TRIAL_CARD_MESSAGE_INSERT_CARD_DETAIL = 26,
    TRIAL_CARD_MESSAGE_NO_SPACE = 27,
    TRIAL_CARD_MESSAGE_NO_SPACE_DETAIL = 28,
    TRIAL_CARD_MESSAGE_CONTINUE_WITHOUT_SAVE = 29,
    TRIAL_CARD_MESSAGE_KEEP_INSERTED = 33,
    TRIAL_CARD_MESSAGE_DELETING = 34,
    TRIAL_CARD_MESSAGE_DELETE_COMPLETE = 35,
    TRIAL_CARD_MESSAGE_DELETE_FAILED = 36,
    TRIAL_CARD_MESSAGE_COPYING = 37,
    TRIAL_CARD_MESSAGE_COPY_COMPLETE = 38,
    TRIAL_CARD_MESSAGE_COPY_FAILED = 39,
    TRIAL_CARD_MESSAGE_NEW_FILE = 40,
    TRIAL_CARD_MESSAGE_CONFIRM_NEW_FILE = 41,
    TRIAL_CARD_MESSAGE_SAVE_BEFORE_EXIT = 47,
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
/* Missing-card paths also reset this shared choice to No. */
extern short TrialMenuConfirmationChoice;
extern char *TrialMenuFileMessages[8];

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
    TRIAL_MENU_TITLE = 0,
    TRIAL_MENU_PLAY_LIST = 1,
    TRIAL_MENU_BRIEFING = 2,
    TRIAL_MENU_RESULTS = 3,
    TRIAL_MENU_EDIT_LIST = 4,
    TRIAL_MENU_MISSION_SETTINGS = 5,
    TRIAL_MENU_NAME_ENTRY = 6,
    TRIAL_MENU_SAVE_LIST = 7,
    TRIAL_MENU_RESULTS_SAVE = 8,
    TRIAL_MENU_RECORD_NAME = 9,
    TRIAL_MENU_EXIT = 10,
    TRIAL_MENU_EDIT_SELECTED_MISSION = 11,
    TRIAL_MENU_CANCEL_SETTINGS = 12,
    TRIAL_MENU_START_MISSION = 13,
    TRIAL_MENU_REPLAY = 14,
    TRIAL_MENU_RETURN_CALLER = 15,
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
enum {
    TRIAL_PRESET_COUNT = 32,
    TRIAL_PRESET_SET_COUNT = 16,
    TRIAL_PRESET_MAP_UNLOCK_BASE = 4,
    TRIAL_MISSION_LIST_ROWS = 4,
    TRIAL_SAVE_LIST_ROWS = 8
};
/* Preset missions 4..15 also gate the twelve editable maps. Completing a
 * first-set mission unlocks its partner sixteen entries later. */
extern unsigned char TrialMenuPresetUnlocked[TRIAL_PRESET_COUNT];
extern TrialMenuMissionSettings *TrialMenuPresetSettings;
extern unsigned char TrialMenuPresetMissionIndices[TRIAL_PRESET_COUNT];
extern short TrialMenuPresetEditingEnabled;
extern short TrialMenuSettingRow, TrialMenuSettingsTextPending;
extern char *TrialMenuObjectiveNames[], *TrialMenuCharacterNames[];
enum TrialMenuCommonLabel {
    TRIAL_MENU_LABEL_NONE,
    TRIAL_MENU_LABEL_EDIT,
    TRIAL_MENU_LABEL_ERASE,
    TRIAL_MENU_LABEL_DELETE,
    TRIAL_MENU_LABEL_COPY,
    TRIAL_MENU_LABEL_CANCEL,
    TRIAL_MENU_LABEL_CONFIRM,
    TRIAL_MENU_LABEL_STEALTH,
    TRIAL_MENU_LABEL_TIME_LIMIT,
    TRIAL_MENU_LABEL_STEALTH_REQUIRED,
    TRIAL_MENU_LABEL_STEALTH_OPTIONAL,
    TRIAL_MENU_LABEL_COUNT
};
extern char *TrialMenuCommonLabels[TRIAL_MENU_LABEL_COUNT];
extern char TrialMissionFilePrefix[TRIAL_MISSION_FILE_PREFIX_LENGTH + 1];
extern char TrialMissionFileIdFormat[];
extern char TrialMissionAuthorOpen[], TrialMissionAuthorClose[];
extern char *TrialMenuMapNames[TRIAL_MAP_COUNT];
enum TrialMissionList {
    TRIAL_LIST_WORKING = 0,
    TRIAL_LIST_PRESETS = 1,
    TRIAL_LIST_CARD_1 = 2,
    TRIAL_LIST_CARD_2 = 3,
    TRIAL_LIST_COUNT = 4
};
/* Negative counts describe a card list before any mission can be selected. */
enum TrialMissionListStatus {
    TRIAL_LIST_UNSCANNED = -3,
    TRIAL_LIST_UNFORMATTED = -2,
    TRIAL_LIST_MISSING = -1
};
/* The working entry aliases WorkingSettings; the card entries have fixed
 * caches, while the preview loader allocates the unlocked preset list. */
extern TrialMenuMissionSettings *TrialMenuMissionLists[TRIAL_LIST_COUNT];
/* Each backing interval is 2 KiB; the scan/compaction limit remains fifteen
 * directory entries. The original array declarations are not known. */
extern TrialMenuMissionSettings TrialMenuCardSettings0[], TrialMenuCardSettings1[];
extern short TrialMenuMissionCounts[TRIAL_LIST_COUNT];
extern char TrialMenuCardFileNames[MENU_CARD_PORT_COUNT]
                                 [MENU_CARD_DIRECTORY_ENTRIES]
                                 [TRIAL_CARD_FILENAME_BYTES];
enum TrialMenuCacheOperation {
    TRIAL_CACHE_REMOVE = 1,
    TRIAL_CACHE_PUBLISH = 2
};

/* Card transfers occupy the upper bits of the file page's state word. */
enum TrialMenuFileTransferPhase {
    TRIAL_TRANSFER_ACTIVE = 0x1000,
    TRIAL_TRANSFER_PHASE_MASK = 0xeff0,
    TRIAL_TRANSFER_PAGE_MASK = 15,
    TRIAL_TRANSFER_CHECK = 0x10,
    TRIAL_TRANSFER_CHECK_DIRECTORY = 0x20,
    TRIAL_TRANSFER_SCAN_DIRECTORY = 0x30,
    TRIAL_TRANSFER_FORMAT = 0x60,
    TRIAL_TRANSFER_READ_SETTINGS = 0x80,
    TRIAL_TRANSFER_READ_FAILED = 0x90,
    TRIAL_TRANSFER_ACCEPT_READ = 0xa0,
    TRIAL_TRANSFER_START_READ = 0xb0,
    TRIAL_TRANSFER_READ_MISSION = 0xc0,
    TRIAL_TRANSFER_MISSION_READ_FAILED = 0xd0,
    TRIAL_TRANSFER_ACCEPT_OVERWRITE = 0xe0,
    TRIAL_TRANSFER_START_WRITE = 0xf0,
    TRIAL_TRANSFER_WRITE = 0x100,
    TRIAL_TRANSFER_WRITE_COMPLETE = 0x110,
    TRIAL_TRANSFER_WRITE_FAILED = 0x120,
    TRIAL_TRANSFER_ACCEPT_NEW = 0x130,
    TRIAL_TRANSFER_CREATE_WAIT_FIRST = 0x140,
    TRIAL_TRANSFER_CREATE_WAIT_SECOND = 0x150,
    TRIAL_TRANSFER_CREATE = 0x160,
    TRIAL_TRANSFER_FULL = 0x170,
    TRIAL_TRANSFER_COPY_ACCEPT_SOURCE = 0x180,
    TRIAL_TRANSFER_COPY_START_READ = 0x190,
    TRIAL_TRANSFER_COPY_READ = 0x1a0,
    TRIAL_TRANSFER_COPY_COMPLETE = 0x1b0,
    TRIAL_TRANSFER_COPY_FAILED = 0x1c0,
    TRIAL_TRANSFER_COPY_MISSING = 0x1d0
};
enum TrialMenuFileSaveMode {
    TRIAL_FILE_SAVE_NONE,
    TRIAL_FILE_SAVE_NEW,
    TRIAL_FILE_SAVE_OVERWRITE,
    TRIAL_FILE_SAVE_CANCEL
};
extern short TrialMenuCardCachedCount, TrialMenuCardScanIndex;
extern short TrialMenuSelectedMission, TrialMenuMissionListTop;
extern int TrialMenuFileSaveMode;
/* -1 means no copy destination is selected. */
extern int TrialMenuCopyDestinationPort;

enum TrialMenuSaveListPhase {
    TRIAL_SAVE_LIST_SELECT = 0,
    TRIAL_SAVE_LIST_OVERWRITE = 1,
    TRIAL_SAVE_LIST_NEW = 2
};
extern short TrialMenuSaveListIndex, TrialMenuSaveListPhase;
extern short TrialMenuSaveListSelection, TrialMenuSaveListFirst;
extern short TrialMenuSelectedList;
extern int TrialMenuSelectedPort, TrialMenuSaveListWait;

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

/* The resident dispatcher calls these pages in TRIAL.EXE and menulay.bin. */
int UpdateTrialTitleMenu(void);
int UpdateTrialMissionPlayList(void);
int UpdateTrialBriefingPage(int starting_mission);
int UpdateTrialResults(void);
int UpdateTrialMissionEditList(void);
int UpdateTrialMissionSettings(void);
int UpdateTrialNameEntry(void);
int UpdateTrialMissionSaveList(short initial_phase);
int UpdateTrialResultsSave(void);
int UpdateTrialRecordName(void);
void PlayTrialMissionBriefing(TrialMenuMissionSettings *settings);

/* Preview resources are owned by the overlay and released by the host session. */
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
/* These five notices retain the caller's port argument but do not use it. */
int DrawTrialCardWriting(int port);
int DrawTrialCardReadFailure(int port);
int DrawTrialCardWriteFailure(int port);
int DrawTrialCardWriteComplete(int port);
int DrawTrialCardFull(int port);
void DrawTrialCardActivity(void);
int UpdateTrialFileTransfer(unsigned short *state);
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
