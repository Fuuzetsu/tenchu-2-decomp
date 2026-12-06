#ifndef TENCHU2_MENU_CARD_H
#define TENCHU2_MENU_CARD_H

#include "menu.h"
#include "save_state.h"

enum MenuCardLimits {
    MENU_CARD_PORT_COUNT = 2,
    MENU_CARD_DIRECTORY_ENTRIES = 15,
    /* Game buffer, inferred from three complete 32-byte storage intervals. */
    MENU_CARD_FILE_NAME_BYTES = 32,
    MENU_CARD_USABLE_BLOCKS = 15,
    MENU_CARD_BLOCK_SHIFT = 13,
    MENU_CARD_IDLE_SCAN_TICKS = 5,
    MENU_CARD_CHECK_TICKS = 60
};

/* The game polls the SDK; these names describe only its call interface. */
enum MenuCardSyncMode {
    MENU_CARD_SYNC_WAIT = 0,
    MENU_CARD_SYNC_POLL = 1
};

enum MenuCardSyncStatus {
    MENU_CARD_SYNC_IDLE = -1,
    MENU_CARD_SYNC_BUSY = 0,
    MENU_CARD_SYNC_COMPLETE = 1
};

/* The SDK directory ABI is 40 bytes; the game reads the name and byte size. */
typedef struct MenuCardDirectoryEntry {
    char name[20];
    int attributes, size;
    struct MenuCardDirectoryEntry *next;
    int head;
    unsigned char system[4];
} MenuCardDirectoryEntry;

/* The first 512 bytes of a save block, before the game payload. */
typedef struct MenuCardFileHeader {
    unsigned char magic[2], icon_type, blocks;
    char title[64];
    unsigned char reserved[28];
    unsigned short palette[16];
    unsigned char icons[3][128];
} MenuCardFileHeader;

enum MenuCardResultCode {
    /* Assigned by the game when the SDK declines to start a request. */
    MENU_CARD_RESULT_REJECTED = -1,
    MENU_CARD_RESULT_OK = 0,
    MENU_CARD_RESULT_MISSING = 1,
    MENU_CARD_RESULT_DAMAGED = 2,
    MENU_CARD_RESULT_NEW = 3,
    MENU_CARD_RESULT_UNFORMATTED = 4,
    MENU_CARD_RESULT_FULL = 7
};

enum MenuCardStatusFlags {
    MENU_CARD_ACCEPT_PENDING = 2,
    MENU_CARD_READ_PENDING = 4,
    MENU_CARD_WRITE_PENDING = 8,
    MENU_CARD_UNFORMATTED = 0x20,
    MENU_CARD_DAMAGED = 0x40,
    MENU_CARD_MISSING = 0x80,
    MENU_CARD_CHECK_AGAIN = 0x100,
    MENU_CARD_IGNORE_UNFORMATTED = 0x200,
    MENU_CARD_REFRESH_PENDING = 0x1000
};

enum MenuCardLoadPhase {
    MENU_CARD_LOAD_INIT = 0,
    MENU_CARD_LOAD_CHECK = 2,
    MENU_CARD_LOAD_READ = 3,
    MENU_CARD_LOAD_DONE = 4,
    MENU_CARD_LOAD_FAILED = 5,
    MENU_CARD_LOAD_UNFORMATTED = 13,
    MENU_CARD_LOAD_MISSING = 22,
    MENU_CARD_LOAD_NO_SAVE = 23
};

enum MenuCardSavePhase {
    MENU_CARD_SAVE_INIT = 0,
    MENU_CARD_SAVE_CHECK = 2,
    MENU_CARD_SAVE_CREATE_FRAME1 = 6,
    MENU_CARD_SAVE_CREATE_FRAME2 = 7,
    MENU_CARD_SAVE_CREATE = 8,
    MENU_CARD_SAVE_OVERWRITE = 9,
    MENU_CARD_SAVE_WRITE = 10,
    MENU_CARD_SAVE_DONE = 11,
    MENU_CARD_SAVE_FAILED = 12,
    MENU_CARD_SAVE_UNFORMATTED = 13,
    MENU_CARD_SAVE_FORMAT_FRAME1 = 14,
    MENU_CARD_SAVE_FORMAT_FRAME2 = 15,
    MENU_CARD_SAVE_FORMAT_FRAME3 = 16,
    MENU_CARD_SAVE_FORMAT = 17,
    MENU_CARD_SAVE_FORMAT_FAILED = 18,
    MENU_CARD_SAVE_FORMAT_DONE = 19,
    MENU_CARD_SAVE_CONFIRM_OVERWRITE = 20,
    MENU_CARD_SAVE_FULL = 21,
    MENU_CARD_SAVE_MISSING = 22,
    MENU_CARD_SAVE_CONFIRM_CREATE = 23
};

/* Startup keeps its own state/buffer. The format states are retained even
 * though no transition in this controller enters FORMAT_FRAME1. */
enum StartupCardPhase {
    STARTUP_CARD_INIT = 0,
    STARTUP_CARD_SYNC = 1,
    STARTUP_CARD_CHECK = 2,
    STARTUP_CARD_READ = 3,
    STARTUP_CARD_DONE = 4,
    STARTUP_CARD_FAILED = 5,
    STARTUP_CARD_UNFORMATTED = 13,
    STARTUP_CARD_FORMAT_FRAME1 = 14,
    STARTUP_CARD_FORMAT_FRAME2 = 15,
    STARTUP_CARD_FORMAT_FRAME3 = 16,
    STARTUP_CARD_FORMAT = 17,
    STARTUP_CARD_FORMAT_FAILED = 18,
    STARTUP_CARD_FORMAT_DONE = 19,
    STARTUP_CARD_MISSING = 22,
    STARTUP_CARD_NO_SAVE = 23
};

enum MenuCardMessage {
    MENU_CARD_MESSAGE_MISSING = 3,
    MENU_CARD_MESSAGE_MISSING_DETAIL = 4,
    MENU_CARD_MESSAGE_UNFORMATTED = 6,
    MENU_CARD_MESSAGE_UNFORMATTED_DETAIL = 7,
    MENU_CARD_MESSAGE_FORMAT_PROMPT = 8,
    MENU_CARD_MESSAGE_NO_SAVE = 9,
    MENU_CARD_MESSAGE_FULL = 10,
    MENU_CARD_MESSAGE_FULL_DETAIL = 11,
    MENU_CARD_MESSAGE_READING = 12,
    MENU_CARD_MESSAGE_WRITING = 13,
    MENU_CARD_MESSAGE_LOAD_DONE = 14,
    MENU_CARD_MESSAGE_SAVE_DONE = 15,
    MENU_CARD_MESSAGE_FORMATTING = 16,
    MENU_CARD_MESSAGE_FORMAT_DONE = 17,
    MENU_CARD_MESSAGE_FORMAT_FAILED = 18,
    MENU_CARD_MESSAGE_LOAD_FAILED = 19,
    MENU_CARD_MESSAGE_SAVE_FAILED = 20,
    MENU_CARD_MESSAGE_OVERWRITE = 21,
    MENU_CARD_MESSAGE_CHECKING = 22,
    MENU_CARD_MESSAGE_INSERT_CARD = 24,
    MENU_CARD_MESSAGE_INSERT_CARD_DETAIL = 25,
    MENU_CARD_MESSAGE_CONTINUE_WITHOUT_SAVE = 28,
    MENU_CARD_MESSAGE_NO_FREE_SPACE = 30,
    MENU_CARD_MESSAGE_KEEP_INSERTED = 32,
    MENU_CARD_MESSAGE_CREATE = 40,
    MENU_CARD_MESSAGE_INSERT_TO_SAVE = 44,
    MENU_CARD_MESSAGE_INSERT_TO_SAVE_DETAIL = 45
};

enum MenuSaveFileLayout {
    MENU_SAVE_BLOCK_BYTES = 1 << MENU_CARD_BLOCK_SHIFT,
    MENU_SAVE_PAYLOAD_OFFSET = 512,
    MENU_SAVE_ICON_ONE_FRAME = 0x11,
    MENU_SAVE_ICON_THREE_FRAMES = 0x13
};

enum MenuCardChoice {
    MENU_CARD_YES = 0,
    MENU_CARD_NO = 1
};

extern char *MenuCardMessages[48], *MenuCardChoices[];
extern const char MenuSaveFileName[13];
extern char MenuCardFileName[MENU_CARD_FILE_NAME_BYTES], MenuCardPortLabel[];
extern MenuCardDirectoryEntry MenuCardDirectory[MENU_CARD_PORT_COUNT][MENU_CARD_DIRECTORY_ENTRIES];
extern int MenuCardResult, MenuCardDirectoryCounts[];
/* Idle scans do not publish an active explicit request here. */
extern int MenuCardActiveOperation;
extern int MenuCardTransferBytes, MenuCardTransferOffset;
extern void *MenuCardTransferBuffer;
extern int MenuCardLoadState, MenuCardLoadTicks;
extern char *MenuCardLoadBuffer;
extern int MenuCardSaveState, MenuCardSaveTicks, MenuCardSaveChoice;
extern char *MenuCardSaveBuffer;
extern const char MenuSaveTitle[];
extern int StartupCardState, StartupCardTicks, StartupCardMissingRetries;
extern int StartupCardChecked;
extern char *StartupCardBuffer;

/* A negative port drains completion only; values above one alternate ports. */
int PollMenuMemoryCard(int port);
void StopMenuMemoryCard(void);
int SyncMenuMemoryCard(int mode);
int ReadMenuCardDirectory(int port);
void InitMenuCardFileHeader(MenuCardFileHeader *header, const char *title);

extern unsigned char MenuCardIconPalette[32], MenuCardIconFrames[3][128];

extern int MenuCardCommand, MenuCardBlocksUsed[];
extern int MenuCardLastPort, MenuCardActivePort, MenuCardExplicitCheck;
extern int MenuCardScanPort, MenuCardIdleTicks, MenuCardSkipNextScan;
extern void (*MenuCardCompletionCallback)(void);
extern char MenuCardAllFiles[];

/* Opaque PsyQ call boundaries used by the game service. */
void MemCardInit(int use_rom_control);
void MemCardStart(void);
void MemCardStop(void);
void MemCardEnd(void);
int MemCardSync(int mode, int *command, int *result);
int MemCardExist(int channel);
int MemCardFormat(int channel);
int MemCardCreateFile(int channel, const char *name, int blocks);
int MemCardAccept(int channel);
int MemCardReadFile(int channel, char *name, void *data, int offset, int size);
int MemCardWriteFile(int channel, char *name, void *data, int offset, int size);
int MemCardGetDirentry(int channel, char *pattern, MenuCardDirectoryEntry *entries,
                      int *count, int offset, int limit);

#endif
