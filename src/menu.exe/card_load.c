#include "audio.h"
#include "memory.h"
#include "menu_card.h"

int sprintf(char *destination, const char *format, ...);
int strcmp(const char *first, const char *second);
void *memcpy(void *destination, const void *source, unsigned int size);

int UpdateMenuCardLoad(void)
{
    char message[64];
    int file_index;
    GameSaveState *loaded_save;
    void *read_buffer;

    PollMenuMemoryCard(0);
    switch (MenuCardLoadState) {
    case MENU_CARD_LOAD_INIT:
        if (MenuCardLoadBuffer) {
            vfree(MenuCardLoadBuffer);
            MenuCardLoadBuffer = 0;
        }
        MenuCardLoadTicks = 0;
        MenuCardLoadState = MENU_CARD_LOAD_CHECK;
    case MENU_CARD_LOAD_CHECK:
        sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_CHECKING], MenuCardPortLabel);
        DrawCenteredMenuText(message, 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        if (MenuCardLoadTicks++ <= MENU_CARD_CHECK_TICKS || MenuCardActiveOperation)
            break;
        if (MenuCardFlags[0] & MENU_CARD_MISSING) {
            MenuCardLoadState = MENU_CARD_LOAD_MISSING;
            break;
        }
        if (MenuCardFlags[0] & MENU_CARD_UNFORMATTED) {
            MenuCardLoadState = MENU_CARD_LOAD_UNFORMATTED;
            break;
        }
        for (file_index = 0; file_index < MenuCardDirectoryCounts[0]; file_index++) {
            if (strcmp(MenuCardDirectory[0][file_index].name, MenuSaveFileName) == 0) {
                MenuCardLoadBuffer = valloc(MENU_SAVE_BLOCK_BYTES);
                memcpy(MenuCardFileName, MenuSaveFileName, sizeof(MenuSaveFileName));
                read_buffer = MenuCardLoadBuffer;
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
            MenuCardLoadState = MENU_CARD_LOAD_NO_SAVE;
            break;
        }
        MenuCardLoadState = MENU_CARD_LOAD_READ;
        break;
    case MENU_CARD_LOAD_MISSING:
        sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_MISSING], MenuCardPortLabel);
        DrawCenteredMenuText(message, 0, -10, -1);
        if (MenuCardMessages[MENU_CARD_MESSAGE_MISSING_DETAIL]) {
            sprintf(message, MenuCardMessages[MENU_CARD_MESSAGE_MISSING_DETAIL], MenuCardPortLabel);
            DrawCenteredMenuText(message, 0, 10, -1);
        }
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            MenuCardLoadState = MENU_CARD_LOAD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            MenuCardFlags[0] |= MENU_CARD_CHECK_AGAIN;
            return 1;
        }
        break;
    case MENU_CARD_LOAD_NO_SAVE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_NO_SAVE], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            MenuCardLoadState = MENU_CARD_LOAD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            return 1;
        }
        break;
    case MENU_CARD_LOAD_READ:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_READING], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_KEEP_INSERTED], 0, 10, -1);
        if (MenuCardFlags[0] & MENU_CARD_READ_PENDING)
            break;
        loaded_save = (GameSaveState *)(MenuCardLoadBuffer + MENU_SAVE_PAYLOAD_OFFSET);
        if (MenuCardResult == MENU_CARD_RESULT_OK &&
            CalculateSaveChecksum(loaded_save) == loaded_save->checksum) {
            memcpy(SaveState, loaded_save, sizeof(GameSaveState));
            MenuCardLoadState = MENU_CARD_LOAD_DONE;
        } else
            MenuCardLoadState = MENU_CARD_LOAD_FAILED;
        vfree(MenuCardLoadBuffer);
        MenuCardLoadBuffer = 0;
        break;
    case MENU_CARD_LOAD_FAILED:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_LOAD_FAILED], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            MenuCardLoadState = MENU_CARD_LOAD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            return 1;
        }
        break;
    case MENU_CARD_LOAD_DONE:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_LOAD_DONE], 0, -10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            MenuCardLoadState = MENU_CARD_LOAD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            return 1;
        }
        break;
    case MENU_CARD_LOAD_UNFORMATTED:
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_UNFORMATTED], 0, -10, -1);
        DrawCenteredMenuText(MenuCardMessages[MENU_CARD_MESSAGE_UNFORMATTED_DETAIL], 0, 10, -1);
        DrawMenuButtonPrompts(MENU_PROMPT_CIRCLE_ACKNOWLEDGE, MENU_PROMPT_NONE, MENU_PROMPT_NONE);
        if (~MenuPreviousInput & MenuInput & MENU_BUTTON_CONFIRM) {
            MenuCardLoadState = MENU_CARD_LOAD_INIT;
            PlaySoundEffect(MENU_SOUND_CONFIRM, 127);
            return 1;
        }
        break;
    default:
        break;
    }
    return 0;
}
