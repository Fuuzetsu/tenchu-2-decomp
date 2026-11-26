#ifndef TENCHU2_MENU_CARD_H
#define TENCHU2_MENU_CARD_H

#include "menu.h"
#include "save_state.h"

/* Only the filename is consumed here; card directory entries are 40 bytes. */
typedef struct MenuCardDirectoryEntry {
    char name[20];
    unsigned char unknown14[20];
} MenuCardDirectoryEntry;

enum MenuCardStatusFlags {
    MENU_CARD_READ_PENDING = 4,
    MENU_CARD_UNFORMATTED = 0x20,
    MENU_CARD_MISSING = 0x80,
    MENU_CARD_CHECK_AGAIN = 0x100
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
    MENU_SAVE_PAYLOAD_OFFSET = 512
};

extern char *MenuCardMessages[];
extern const char MenuSaveFileName[13];
extern char MenuCardFileName[], MenuCardPortLabel[];
extern MenuCardDirectoryEntry MenuCardDirectory[];
extern int MenuCardResult, MenuCardDirectoryCounts[], MenuCardActiveOperation;
extern int MenuCardTransferBytes, MenuCardTransferOffset;
extern void *MenuCardTransferBuffer;
extern int MenuCardLoadState, MenuCardLoadTicks;
extern char *MenuCardLoadBuffer;

int PollMenuMemoryCard(int port);

#endif
