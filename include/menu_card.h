#ifndef TENCHU2_MENU_CARD_H
#define TENCHU2_MENU_CARD_H

#include "menu.h"
#include "save_state.h"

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
    MENU_CARD_RESULT_OK = 0,
    MENU_CARD_RESULT_MISSING = 1,
    MENU_CARD_RESULT_DAMAGED = 2,
    MENU_CARD_RESULT_NEW = 3,
    MENU_CARD_RESULT_UNFORMATTED = 4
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

enum MenuCardMessage {
    MENU_CARD_MESSAGE_MISSING = 3,
    MENU_CARD_MESSAGE_MISSING_DETAIL = 4,
    MENU_CARD_MESSAGE_UNFORMATTED = 6,
    MENU_CARD_MESSAGE_UNFORMATTED_DETAIL = 7,
    MENU_CARD_MESSAGE_NO_SAVE = 9,
    MENU_CARD_MESSAGE_READING = 12,
    MENU_CARD_MESSAGE_LOAD_DONE = 14,
    MENU_CARD_MESSAGE_LOAD_FAILED = 19,
    MENU_CARD_MESSAGE_CHECKING = 22,
    MENU_CARD_MESSAGE_KEEP_INSERTED = 32
};

enum MenuSaveFileLayout {
    MENU_SAVE_BLOCK_BYTES = 8192,
    MENU_SAVE_PAYLOAD_OFFSET = 512,
    MENU_SAVE_ICON_THREE_FRAMES = 0x13
};

extern char *MenuCardMessages[];
extern const char MenuSaveFileName[13];
extern char MenuCardFileName[], MenuCardPortLabel[];
extern MenuCardDirectoryEntry MenuCardDirectory[2][15];
extern int MenuCardResult, MenuCardDirectoryCounts[], MenuCardActiveOperation;
extern int MenuCardTransferBytes, MenuCardTransferOffset;
extern void *MenuCardTransferBuffer;
extern int MenuCardLoadState, MenuCardLoadTicks;
extern char *MenuCardLoadBuffer;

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
int MemCardAccept(int channel);
int MemCardReadFile(int channel, char *name, void *data, int offset, int size);
int MemCardWriteFile(int channel, char *name, void *data, int offset, int size);
int MemCardGetDirentry(int channel, char *pattern, MenuCardDirectoryEntry *entries,
                      int *count, int offset, int limit);

#endif
