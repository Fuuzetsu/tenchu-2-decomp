#include "menu_card.h"

/* Explicit requests and alternating idle scans share the completion state. */
int PollMenuMemoryCard(int port)
{
    int status, accepted = 1, operation;

    /* Pending requests take priority over the alternating idle scan. */
    status = SyncMenuMemoryCard(MENU_CARD_SYNC_POLL);
    switch (status) {
    case MENU_CARD_SYNC_BUSY:
        break;
    case MENU_CARD_SYNC_IDLE:
        if (port < 0)
            break;
        MenuCardActivePort = MenuCardPort;
        operation = MenuCardOperation;
        switch (operation) {
        case MENU_CARD_OP_EXIST:
            accepted = MemCardExist(MenuCardPort << 4);
            MenuCardExplicitCheck = operation;
            MenuCardLastPort = MenuCardPort;
            break;
        case MENU_CARD_OP_ACCEPT:
            accepted = MemCardAccept(MenuCardPort << 4);
            MenuCardLastPort = MenuCardPort;
            break;
        case MENU_CARD_OP_READ:
            accepted = MemCardReadFile(MenuCardPort << 4, MenuCardFileName,
                MenuCardTransferBuffer, MenuCardTransferOffset, MenuCardTransferBytes);
            MenuCardLastPort = MenuCardPort;
            break;
        case MENU_CARD_OP_WRITE:
            accepted = MemCardWriteFile(MenuCardPort << 4, MenuCardFileName,
                MenuCardTransferBuffer, MenuCardTransferOffset, MenuCardTransferBytes);
            MenuCardLastPort = MenuCardPort;
            break;
        default:
            if (MenuCardIdleTicks++ >= MENU_CARD_IDLE_SCAN_TICKS) {
                if (port > MENU_CARD_PORT_COUNT - 1)
                    MenuCardScanPort ^= 1;
                else {
                    MenuCardScanPort = port;
                    MenuCardPort = port;
                    MenuCardLastPort = port;
                }
                accepted = MemCardExist(MenuCardScanPort << 4);
                MenuCardActivePort = MenuCardScanPort;
            } else
                MenuCardOperation = MENU_CARD_OP_NONE;
            break;
        }
        /* Automatic existence scans leave this explicit-request slot empty. */
        MenuCardActiveOperation = MenuCardOperation;
        MenuCardOperation = MENU_CARD_OP_NONE;
        if (!accepted) {
            MenuCardResult = MENU_CARD_RESULT_REJECTED;
            MenuCardActiveOperation = MENU_CARD_OP_NONE;
            MenuCardFlags[MenuCardActivePort] = MENU_CARD_DAMAGED;
        }
        break;
    case MENU_CARD_SYNC_COMPLETE:
        if (MenuCardCompletionCallback)
            MenuCardCompletionCallback();
        switch (MenuCardCommand) {
        case MENU_CARD_OP_EXIST:
            MenuCardFlags[MenuCardActivePort] &= ~MENU_CARD_MISSING;
            if (!MenuCardExplicitCheck) {
                if (MenuCardSkipNextScan) {
                    MenuCardSkipNextScan = 0;
                    break;
                }
            } else {
                MenuCardFlags[MenuCardActivePort] &= ~MENU_CARD_CHECK_PENDING;
                MenuCardExplicitCheck = 0;
            }
            switch (MenuCardResult) {
            case MENU_CARD_RESULT_OK:
                if (MenuCardFlags[MenuCardActivePort] & MENU_CARD_CHECK_AGAIN) {
                    MenuCardPort = MenuCardActivePort;
                    MenuCardFlags[MenuCardPort] |= MENU_CARD_ACCEPT_PENDING;
                    MenuCardOperation = MENU_CARD_OP_ACCEPT;
                    MenuCardFlags[MenuCardActivePort] |= MENU_CARD_REFRESH_PENDING;
                }
                break;
            case MENU_CARD_RESULT_NEW:
                MenuCardFlags[MenuCardActivePort] &= ~MENU_CARD_IGNORE_UNFORMATTED;
                MenuCardFlags[MenuCardActivePort] |= MENU_CARD_CHECK_AGAIN | MENU_CARD_REFRESH_PENDING;
                MenuCardOperation = MENU_CARD_OP_ACCEPT;
                MenuCardPort = MenuCardActivePort;
                MenuCardFlags[MenuCardPort] |= MENU_CARD_ACCEPT_PENDING;
                break;
            case MENU_CARD_RESULT_MISSING:
                MenuCardFlags[MenuCardActivePort] |= MENU_CARD_MISSING;
                break;
            case MENU_CARD_RESULT_DAMAGED:
                MenuCardFlags[MenuCardActivePort] |= MENU_CARD_DAMAGED;
                break;
            }
            break;
        case MENU_CARD_OP_ACCEPT:
            MenuCardFlags[MenuCardActivePort] &= ~MENU_CARD_REFRESH_PENDING;
            MenuCardFlags[MenuCardActivePort] &= ~(MENU_CARD_CHECK_AGAIN | MENU_CARD_ACCEPT_PENDING);
            switch (MenuCardResult) {
            case MENU_CARD_RESULT_OK:
            case MENU_CARD_RESULT_NEW:
                if (ReadMenuCardDirectory(MenuCardActivePort) == MENU_CARD_RESULT_OK)
                    MenuCardFlags[MenuCardActivePort] &= ~MENU_CARD_UNFORMATTED;
                break;
            case MENU_CARD_RESULT_UNFORMATTED:
                if (MenuCardFlags[MenuCardActivePort] & MENU_CARD_IGNORE_UNFORMATTED)
                    MenuCardFlags[MenuCardActivePort] &= ~MENU_CARD_UNFORMATTED;
                else
                    MenuCardFlags[MenuCardActivePort] |= MENU_CARD_UNFORMATTED;
                break;
            case MENU_CARD_RESULT_MISSING:
                MenuCardFlags[MenuCardActivePort] |= MENU_CARD_MISSING;
                break;
            case MENU_CARD_RESULT_DAMAGED:
                MenuCardFlags[MenuCardActivePort] |= MENU_CARD_DAMAGED;
                break;
            }
            break;
        case MENU_CARD_OP_READ:
            MenuCardFlags[MenuCardActivePort] &= ~MENU_CARD_READ_PENDING;
            break;
        case MENU_CARD_OP_WRITE:
            MenuCardFlags[MenuCardActivePort] &= ~MENU_CARD_WRITE_PENDING;
            break;
        }
        if (port < 0) {
            MenuCardActiveOperation = MENU_CARD_OP_NONE;
            MenuCardOperation = MENU_CARD_OP_NONE;
        }
        MenuCardIdleTicks = 0;
        break;
    }
    return status;
}
