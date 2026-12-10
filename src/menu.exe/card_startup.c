#include "audio.h"
#include "memory.h"
#include "menu_card.h"
#include "pad.h"

int sprintf(char *destination, const char *format, ...);
int strcmp(const char *first, const char *second);
void *memcpy(void *destination, const void *source, unsigned int size);

int PollStartupMemoryCard(void)
{
    char message[64];
    int file_index;
    GameSaveState *loaded_save;
    void *read_buffer;

    /* main also reads the ports after an unfinished iteration. */
    MenuPreviousInput = MenuInput;
    MenuInput = ReadPadPorts();
    if (MenuCardFlags[0] & MENU_CARD_MISSING) {
        switch (StartupCardState) {
        case STARTUP_CARD_INIT:
        case STARTUP_CARD_CHECK:
        /* The startup guard retains these save-dialog exclusions without
         * corresponding action cases in this controller. */
        case MENU_CARD_SAVE_DONE:
        case MENU_CARD_SAVE_FAILED:
        case STARTUP_CARD_FORMAT_FAILED:
        case STARTUP_CARD_FORMAT_DONE:
        case MENU_CARD_SAVE_FULL:
            break;
        default:
            if (StartupCardBuffer) {
                vfree(StartupCardBuffer);
                StartupCardBuffer = 0;
            }
            StartupCardState = STARTUP_CARD_MISSING;
            break;
        }
    }
    PollMenuMemoryCard(0);
    switch (StartupCardState) {
    case STARTUP_CARD_INIT:
        if (StartupCardBuffer) {
            vfree(StartupCardBuffer);
            StartupCardBuffer = 0;
        }
        StartupCardTicks = 0;
        StartupCardState = STARTUP_CARD_SYNC;
    case STARTUP_CARD_SYNC:
        SyncMenuMemoryCard(MENU_CARD_SYNC_WAIT);
        if (MenuCardCommand == MENU_CARD_OP_EXIST) {
            if (MenuCardResult == MENU_CARD_RESULT_MISSING)
                StartupCardState = STARTUP_CARD_MISSING;
            else
                StartupCardState = STARTUP_CARD_CHECK;
        }
        break;
    case STARTUP_CARD_CHECK:
        sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_CHECKING], MenuCardPortLabel);
        DrawCenteredMenuText(message, 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        if (StartupCardTicks++ <= MENU_CARD_CHECK_TICKS || MenuCardActiveOperation)
            break;
        StartupCardTicks = 0;
        StartupCardChecked = 1;
        if (MenuCardFlags[0] & MENU_CARD_MISSING) {
            StartupCardState = STARTUP_CARD_MISSING;
            break;
        }
        if (MenuCardFlags[0] & MENU_CARD_UNFORMATTED) {
            StartupCardMissingRetries = 0;
            StartupCardState = STARTUP_CARD_UNFORMATTED;
            break;
        }
        StartupCardMissingRetries = 0;
        for (file_index = 0; file_index < MenuCardDirectoryCounts[0]; file_index++) {
            if (strcmp(MenuCardDirectory[0][file_index].name, MenuSaveFileName) == 0) {
                StartupCardBuffer = valloc(MENU_SAVE_BLOCK_BYTES);
                memcpy(MenuCardFileName, MenuSaveFileName, sizeof(MenuSaveFileName));
                read_buffer = StartupCardBuffer;
                MenuCardTransferBytes = MENU_SAVE_BLOCK_BYTES;
                MenuCardPort = 0;
                MenuCardTransferOffset = 0;
                MenuCardOperation = MENU_CARD_OP_READ;
                MenuCardTransferBuffer = read_buffer;
                MenuCardFlags[0] |= MENU_CARD_READ_PENDING;
                break;
            }
        }
        if (file_index >= MenuCardDirectoryCounts[0]) {
            StartupCardState = STARTUP_CARD_NO_SAVE;
            break;
        }
        StartupCardState = STARTUP_CARD_READ;
        break;
    case STARTUP_CARD_MISSING:
        if (MenuCardMessages[MENU_CARD_MESSAGE_MISSING_DETAIL]) {
            sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_MISSING], MenuCardPortLabel);
            DrawCenteredMenuText(message, 0, -30, -1);
            sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_MISSING_DETAIL], MenuCardPortLabel);
        } else
            sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_MISSING], MenuCardPortLabel);
        DrawCenteredMenuText(message, 0, -10, -1);
        if (MenuCardMessages[MENU_CARD_MESSAGE_INSERT_TO_SAVE_DETAIL]) {
            DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_INSERT_TO_SAVE], 0, 10, -1);
            DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_INSERT_TO_SAVE_DETAIL], 0, 30, -1);
        } else
            DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_INSERT_TO_SAVE], 0, 10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (StartupCardMissingRetries > 0) {
            StartupCardMissingRetries = 0;
            return 1;
        }
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            StartupCardState = STARTUP_CARD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            StartupCardMissingRetries++;
        }
        break;
    case STARTUP_CARD_NO_SAVE:
        StartupCardState = STARTUP_CARD_INIT;
        MenuCardFlags[0] |= MENU_CARD_CHECK_AGAIN;
        return 1;
    case STARTUP_CARD_READ:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_READING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        if (MenuCardFlags[0] & MENU_CARD_READ_PENDING)
            break;
        loaded_save = (GameSaveState *)(StartupCardBuffer + MENU_SAVE_PAYLOAD_OFFSET);
        if (MenuCardResult == MENU_CARD_RESULT_OK &&
            CalculateSaveChecksum(loaded_save) == loaded_save->checksum) {
            memcpy(SaveState, loaded_save, sizeof(GameSaveState));
            StartupCardState = STARTUP_CARD_DONE;
        } else
            StartupCardState = STARTUP_CARD_FAILED;
        vfree(StartupCardBuffer);
        StartupCardBuffer = 0;
        break;
    case STARTUP_CARD_FAILED:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_LOAD_FAILED], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            StartupCardState = STARTUP_CARD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            return 1;
        }
        break;
    case STARTUP_CARD_DONE:
        StartupCardState = STARTUP_CARD_INIT;
        return 1;
    case STARTUP_CARD_UNFORMATTED:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_UNFORMATTED], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_UNFORMATTED_DETAIL], 0, 10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            StartupCardState = STARTUP_CARD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            return 1;
        }
        break;
    case STARTUP_CARD_FORMAT_FRAME1:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMATTING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        StartupCardState = STARTUP_CARD_FORMAT_FRAME2;
        break;
    case STARTUP_CARD_FORMAT_FRAME2:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMATTING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        StartupCardState = STARTUP_CARD_FORMAT_FRAME3;
        break;
    case STARTUP_CARD_FORMAT_FRAME3:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMATTING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        StartupCardState = STARTUP_CARD_FORMAT;
        break;
    case STARTUP_CARD_FORMAT:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMATTING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        SyncMenuMemoryCard(MENU_CARD_SYNC_WAIT);
        if (MemCardFormat(0) == MENU_CARD_RESULT_OK)
            StartupCardState = STARTUP_CARD_FORMAT_DONE;
        else
            StartupCardState = STARTUP_CARD_FORMAT_FAILED;
        break;
    case STARTUP_CARD_FORMAT_DONE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMAT_DONE], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            StartupCardState = STARTUP_CARD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            MenuCardFlags[0] |= MENU_CARD_CHECK_AGAIN;
            return 1;
        }
        break;
    case STARTUP_CARD_FORMAT_FAILED:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_FORMAT_FAILED], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            StartupCardState = STARTUP_CARD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            MenuCardFlags[0] |= MENU_CARD_CHECK_AGAIN;
            return 1;
        }
        break;
    default:
        break;
    }
    return 0;
}
